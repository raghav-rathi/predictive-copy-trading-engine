"""Unit tests for strategies/markout_1m (batch 59).

Self-contained synthetic-data tests ONLY: no network, no live
API, no files outside a temp dir. Every HTTP call is mocked by
patching the module-level ``fetch_candles`` / ``api_post`` names;
the collector is pointed at a temp dir. Safe to run with HOME
pointed at an empty dir::

    python3 -m unittest discover -s strategies/markout_1m -t . -v
"""

from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))

from strategies.markout_1m import fetch_1m as F1  # noqa: E402
from strategies.markout_1m import markout as M  # noqa: E402
from strategies.markout_1m import persistence as P  # noqa: E402


def _load_collect_1m():
    repo_root = os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    path = os.path.join(repo_root, "scripts", "collect_1m.py")
    spec = importlib.util.spec_from_file_location(
        "test_collect_1m", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _synthetic_candles(start_ms, n, base=100.0):
    """n 1m bars starting at start_ms, close rising 0.1 per bar."""
    return [{"T": start_ms + i * 60_000, "o": base + 0.1 * i,
             "h": base + 0.1 * i + 0.05, "l": base + 0.1 * i - 0.05,
             "c": base + 0.1 * i} for i in range(n)]


def _fill(coin="BTC", t=1796472000000, px=100.0, sz=1.0, direction="Open Long",
          side="B", closed_pnl=0.0, fee=0.0):
    return {"coin": coin, "time": t, "px": str(px), "sz": str(sz),
            "dir": direction, "side": side, "closedPnl": str(closed_pnl),
            "fee": str(fee)}


class TestRetentionProbe(unittest.TestCase):
    def test_cap_hit_exactly_5000(self):
        bars = _synthetic_candles(1796439540000, 5000)
        with mock.patch.object(F1, "fetch_candles", return_value=bars):
            res = F1.probe_retention("BTC", now_ms=1796739480000)
        self.assertEqual(res["bars"], 5000)
        self.assertTrue(res["cap_hit"])
        self.assertEqual(res["earliest_ms"], 1796439540000)
        self.assertEqual(res["earliest_iso"], "2026-12-05T02:59:00Z")
        self.assertAlmostEqual(res["retention_days"], 3.472, places=2)

    def test_no_bars(self):
        with mock.patch.object(F1, "fetch_candles", return_value=[]):
            res = F1.probe_retention("BTC", now_ms=1796739480000)
        self.assertEqual(res["bars"], 0)
        self.assertIsNone(res["earliest_ms"])
        self.assertIsNone(res["earliest_iso"])
        self.assertFalse(res["cap_hit"])
        self.assertEqual(res["span_hours"], 0.0)

    def test_partial_range_no_cap(self):
        bars = _synthetic_candles(1796601600000, 100)
        with mock.patch.object(F1, "fetch_candles", return_value=bars):
            res = F1.probe_retention("BTC", now_ms=1796739480000)
        self.assertEqual(res["bars"], 100)
        self.assertFalse(res["cap_hit"])
        self.assertAlmostEqual(res["span_hours"], 99 / 60, places=2)

    def test_fetch_1m_normalizes(self):
        raw = [{"T": 1796472000000, "o": "100", "h": "101", "l": "99",
                "c": "100.5"}]
        with mock.patch.object(
                F1, "fetch_candles",
                return_value=[{"T": 1796472000000, "o": 100.0, "h": 101.0,
                               "l": 99.0, "c": 100.5}]) as fake:
            out = F1.fetch_1m_candles("BTC", 1796472000000, 1796472060000)
        fake.assert_called_once_with("BTC", 1796472000000, 1796472060000,
                                     interval="1m")
        self.assertEqual(out[0]["c"], 100.5)

    def test_1m_cache_servable_start(self):
        # now = 2026-12-08 14:17 UTC; servable start = now - 4900 min.
        # Start is earlier than that, so the retention clamp binds.
        cache = F1.new_1m_cache(1796178600000, 1796731200000,
                                now_ms=1796739462000)
        self.assertEqual(cache.interval, "1m")
        self.assertEqual(cache.servable_start_ms,
                         1796739462000 - 4900 * 60_000)
        # When the requested start is AFTER the servable start, the
        # requested start binds instead.
        cache2 = F1.new_1m_cache(1796472000000, 1796731200000,
                                 now_ms=1796739462000)
        self.assertEqual(cache2.servable_start_ms, 1796472000000)

    def test_1m_cache_price_lookup(self):
        # Price = close of the 1m candle containing t; None outside.
        bars = _synthetic_candles(1796472000000, 10, base=100.0)
        import strategies.markout_scorer.fetch as FS
        with mock.patch.object(FS, "fetch_candles", return_value=bars):
            cache = F1.new_1m_cache(1796472000000, 1796472600000,
                                    now_ms=1796472600000)
            # t inside bar 5 (T=1796472300000, close 100.5)
            self.assertEqual(cache.price_at_ms("BTC", 1796472330000), 100.5)
            # t before the first bar -> None
            self.assertIsNone(cache.price_at_ms("BTC", 1796471999000))
            # t after the last bar's end -> None (stale price rejected)
            self.assertIsNone(cache.price_at_ms("BTC", 1796472600000))


class TestDirFirstSigning(unittest.TestCase):
    def test_dir_beats_side(self):
        # Batch-57 lesson: side "A" (ask) is a SELL, but dir wins.
        self.assertEqual(M.side_sign(_fill(direction="Open Long", side="A")), 1)
        self.assertEqual(M.side_sign(_fill(direction="Close Short", side="A")), 1)
        self.assertEqual(M.side_sign(_fill(direction="Open Short", side="B")), -1)
        self.assertEqual(M.side_sign(_fill(direction="Close Long", side="B")), -1)

    def test_side_fallback(self):
        self.assertEqual(M.side_sign(_fill(direction="", side="B")), 1)
        self.assertEqual(M.side_sign(_fill(direction="", side="A")), -1)
        self.assertEqual(M.side_sign(_fill(direction="", side="?")), 0)
        self.assertEqual(M.side_sign({}), 0)

    def test_signed_markout_uses_dir(self):
        # Buy 100 -> price 101 at +60s: +100bp. Same fill with side A
        # must give the same answer (dir decides, not side).
        price = lambda coin, t: 101.0  # noqa: E731
        fill = _fill(px=100.0, side="A")
        self.assertAlmostEqual(
            M.signed_markout_bp(fill, price, 60), 100.0)
        # Sell 100 -> price 101 at +60s: -100bp.
        fill = _fill(px=100.0, direction="Open Short", side="B")
        self.assertAlmostEqual(
            M.signed_markout_bp(fill, price, 60), -100.0)

    def test_signed_markout_none_cases(self):
        price = lambda coin, t: 101.0  # noqa: E731
        self.assertIsNone(M.signed_markout_bp(
            _fill(direction="", side=""), price, 60))  # unreadable direction
        self.assertIsNone(M.signed_markout_bp(
            _fill(px=0.0), price, 60))  # non-positive price
        self.assertIsNone(M.signed_markout_bp(
            _fill(), lambda c, t: None, 60))  # no covering price


class TestScoreWallet(unittest.TestCase):
    def _price_fn(self, closes):
        def price_at_ms(coin, t_ms):
            return closes.get(t_ms)
        return price_at_ms

    def test_weighted_markout_and_coverage(self):
        # Two buys at px 100, t and t+60s; +60s price 101 (+100bp),
        # +300s price 102 (+200bp), +600s price 99 (-100bp).
        # Notionals 1.0 and 3.0 -> weighted 60s = +100bp either way.
        fills = [_fill(t=1796472000000, px=100.0, sz=1.0),
                 _fill(t=1796472060000, px=100.0, sz=3.0)]
        closes = {
            1796472060000: 101.0, 1796472120000: 101.0,  # +60s
            1796472300000: 102.0, 1796472360000: 102.0,  # +300s
            1796472600000: 99.0, 1796472660000: 99.0,    # +600s
        }
        out = M.score_wallet(fills, self._price_fn(closes))
        self.assertEqual(out["fills"], 2)
        self.assertAlmostEqual(out["markout_60s_bp"], 100.0)
        self.assertEqual(out["markout_60s_n"], 2)
        self.assertAlmostEqual(out["markout_300s_bp"], 200.0)
        self.assertAlmostEqual(out["markout_600s_bp"], -100.0)

    def test_missing_price_excluded_not_zero(self):
        fills = [_fill(t=1796472000000, px=100.0, sz=1.0)]
        out = M.score_wallet(fills, lambda c, t: None)
        self.assertIsNone(out["markout_60s_bp"])
        self.assertEqual(out["markout_60s_n"], 0)

    def test_net_pnl_and_drawdown(self):
        fills = [
            _fill(t=1796472000000, closed_pnl=10.0, fee=1.0),
            _fill(t=1796472060000, closed_pnl=-25.0, fee=1.0),
            _fill(t=1796472120000, closed_pnl=5.0, fee=1.0),
        ]
        out = M.score_wallet(fills, lambda c, t: None)
        # net: 9 - 26 + 4 = -13
        self.assertAlmostEqual(out["net_pnl_usd"], -13.0)
        # curve: 9 -> -17 -> -13; peak 9, trough -17 -> DD 26
        self.assertAlmostEqual(out["max_dd_usd"], 26.0)

    def test_rank_wallets(self):
        scores = {
            "a": {"fills": 12, "markout_60s_bp": 5.0},
            "b": {"fills": 12, "markout_60s_bp": -3.0},
            "c": {"fills": 5, "markout_60s_bp": 99.0},   # too few fills
            "d": {"fills": 12, "markout_60s_bp": None},  # no markout
        }
        self.assertEqual(M.rank_wallets(scores, horizon_s=60),
                         [("a", 5.0), ("b", -3.0)])


class TestPersistence(unittest.TestCase):
    def test_spearman_perfect(self):
        self.assertAlmostEqual(P.spearman([1, 2, 3], [1, 2, 3]), 1.0)
        self.assertAlmostEqual(P.spearman([1, 2, 3], [3, 2, 1]), -1.0)
        self.assertAlmostEqual(P.spearman([1, 2, 3], [1, 3, 2]), 0.5)

    def test_spearman_constant_is_nan(self):
        self.assertTrue(math.isnan(P.spearman([1, 1, 1], [1, 2, 3])))
        self.assertTrue(math.isnan(P.spearman([], [])))

    def _scores(self, w1, w2):
        s1 = {k: {"fills": 12, "markout_60s_bp": v,
                  "markout_300s_bp": v, "markout_600s_bp": v}
              for k, v in w1.items()}
        s2 = {k: {"fills": 12, "markout_60s_bp": v,
                  "markout_300s_bp": v, "markout_600s_bp": v}
              for k, v in w2.items()}
        return s1, s2

    def test_pass_fail_inconclusive(self):
        wallets = [f"w{i}" for i in range(8)]
        s1, s2 = self._scores(
            {w: float(i) for i, w in enumerate(wallets)},
            {w: float(i) for i, w in enumerate(wallets)})
        res = P.persistence(s1, s2, horizon_s=60)
        self.assertEqual(res["verdict"], "PASS")
        self.assertEqual(res["n"], 8)
        s1, s2 = self._scores(
            {w: float(i) for i, w in enumerate(wallets)},
            {w: float(7 - i) for i, w in enumerate(wallets)})
        res = P.persistence(s1, s2, horizon_s=60)
        self.assertEqual(res["verdict"], "FAIL")
        # Fewer than 8 qualifying wallets -> INCONCLUSIVE, rho shown.
        s1, s2 = self._scores({"a": 1.0, "b": 2.0}, {"a": 1.0, "b": 2.0})
        res = P.persistence(s1, s2, horizon_s=60)
        self.assertEqual(res["verdict"], "INCONCLUSIVE")
        self.assertEqual(res["n"], 2)

    def test_persistence_all_horizons(self):
        wallets = [f"w{i}" for i in range(8)]
        s1, s2 = self._scores(
            {w: float(i) for i, w in enumerate(wallets)},
            {w: float(i) for i, w in enumerate(wallets)})
        all_res = P.persistence_all(s1, s2)
        self.assertEqual(set(all_res), {60, 300, 600})
        self.assertEqual(all_res[300]["verdict"], "PASS")


class TestCollect1m(unittest.TestCase):
    def setUp(self):
        self.mod = _load_collect_1m()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self._orig_cache_dir = self.mod.cache_dir
        self.mod.cache_dir = lambda: self.tmp.name

    def tearDown(self):
        self.mod.cache_dir = self._orig_cache_dir

    def test_append_only_newer_bars(self):
        bars = _synthetic_candles(1796472000000, 5, base=100.0)
        self.assertEqual(self.mod.append_candles("BTC", bars), 5)
        # Re-appending the same bars appends nothing (dedup on T).
        self.assertEqual(self.mod.append_candles("BTC", bars), 0)
        # Older bars are ignored; one newer bar is appended.
        older = _synthetic_candles(1796472000000, 1, base=99.0)
        newer = _synthetic_candles(1796472300000, 1, base=101.0)
        self.assertEqual(self.mod.append_candles("BTC", older), 0)
        self.assertEqual(self.mod.append_candles("BTC", newer), 1)
        stored = self.mod.load_cached("BTC")
        self.assertEqual(len(stored), 6)
        self.assertEqual(stored[1796472300000]["c"], 101.0)

    def test_open_minute_never_stored(self):
        # A bar whose minute has not closed yet (T + 60s > now) is skipped.
        now_ms = 1796472000000 + 30_000  # 30s into the first minute
        bars = _synthetic_candles(1796472000000, 1, base=100.0)
        with mock.patch("time.time", return_value=now_ms / 1000):
            self.assertEqual(self.mod.append_candles("BTC", bars), 0)
        self.assertEqual(self.mod.load_cached("BTC"), {})

    def test_collect_appends_and_rerun_is_noop(self):
        fetched = _synthetic_candles(1796472000000, 10, base=100.0)
        with mock.patch.object(self.mod, "fetch_candles",
                              return_value=fetched):
            res1 = self.mod.collect("BTC", now_ms=1796472600000)
        self.assertEqual(res1["cached_before"], 0)
        self.assertEqual(res1["appended"], 10)
        self.assertEqual(res1["cached_after"], 10)
        with mock.patch.object(self.mod, "fetch_candles",
                              return_value=[]) as fake:
            res2 = self.mod.collect("BTC", now_ms=1796472660000)
        # Second run fetches from newest+60s; nothing new -> 0 appended.
        self.assertEqual(res2["appended"], 0)
        self.assertEqual(res2["cached_after"], 10)
        fake.assert_called_once()
        start_arg = fake.call_args[0][1]
        self.assertEqual(start_arg, 1796472540000 + 60_000)

    def test_collect_empty_cache_fetches_retention_window(self):
        with mock.patch.object(self.mod, "fetch_candles",
                              return_value=[]) as fake:
            self.mod.collect("ETH", now_ms=1796472600000)
        start_arg = fake.call_args[0][1]
        self.assertEqual(start_arg,
                         1796472600000 - 5000 * 60_000)

    def test_load_cached_skips_corrupt_lines(self):
        path = os.path.join(self.tmp.name, "BTC_1m.ndjson")
        with open(path, "w") as fh:
            fh.write("not json\n")
            fh.write(json.dumps({"T": 1796472000000, "o": 1, "h": 1,
                                 "l": 1, "c": 1}) + "\n")
            fh.write("\n")
        stored = self.mod.load_cached("BTC")
        self.assertEqual(list(stored), [1796472000000])


if __name__ == "__main__":
    unittest.main()
