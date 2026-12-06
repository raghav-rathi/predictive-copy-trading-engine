"""Tests for the markout scorer. No network: all HTTP is mocked.

Run: python3 -m unittest discover -s strategies/markout_scorer -t .
"""

import io
import json
import unittest
from unittest import mock

from strategies.markout_scorer import fetch as F
from strategies.markout_scorer import markout as M
from strategies.markout_scorer import persistence as P


def fill(**kw):
    base = {"coin": "BTC", "px": "100", "sz": "1", "dir": "Open Long",
            "time": 1_792_816_800_000, "closedPnl": "0", "fee": "0"}
    base.update(kw)
    return base


def flat_price(px):
    return lambda coin, t_ms: px


class TestSideSign(unittest.TestCase):
    def test_dirs(self):
        self.assertEqual(M.side_sign(fill(dir="Open Long")), 1)
        self.assertEqual(M.side_sign(fill(dir="Close Long")), -1)
        self.assertEqual(M.side_sign(fill(dir="Open Short")), -1)
        self.assertEqual(M.side_sign(fill(dir="Close Short")), 1)

    def test_side_fallback(self):
        self.assertEqual(M.side_sign(fill(dir="", side="B")), 1)
        self.assertEqual(M.side_sign(fill(dir="", side="A")), -1)
        self.assertEqual(M.side_sign(fill(dir="")), 0)


class TestSignedMarkout(unittest.TestCase):
    def test_buy_price_rises_is_positive(self):
        # buy @100, price 101 at +60s -> +100bp
        m = M.signed_markout_bp(fill(px="100"), flat_price(101.0), 60)
        self.assertAlmostEqual(m, 100.0)

    def test_buy_price_falls_is_negative(self):
        m = M.signed_markout_bp(fill(px="100"), flat_price(99.0), 60)
        self.assertAlmostEqual(m, -100.0)

    def test_sell_price_falls_is_positive(self):
        m = M.signed_markout_bp(fill(px="100", dir="Open Short"),
                                flat_price(99.0), 60)
        self.assertAlmostEqual(m, 100.0)

    def test_missing_price_is_none(self):
        m = M.signed_markout_bp(fill(), lambda c, t: None, 60)
        self.assertIsNone(m)

    def test_unreadable_direction_is_none(self):
        m = M.signed_markout_bp(fill(dir=""), flat_price(101.0), 60)
        self.assertIsNone(m)

    def test_horizon_uses_fill_time_plus_horizon(self):
        seen = {}

        def price_fn(coin, t_ms):
            seen["t"] = t_ms
            return 100.0

        M.signed_markout_bp(fill(time=1_000_000), price_fn, 600)
        self.assertEqual(seen["t"], 1_000_000 + 600_000)


class TestMarkout10s(unittest.TestCase):
    def test_uses_first_mid_at_or_after_t_plus_10s(self):
        series = [(1_000_000, 100.0), (1_009_000, 100.5),
                  (1_010_000, 101.0), (1_020_000, 102.0)]
        m = M.markout_10s(series, fill(time=1_000_000, px="100"))
        self.assertAlmostEqual(m, 100.0)  # mid 101.0 at exactly +10s

    def test_series_ending_before_target_is_none(self):
        series = [(1_000_000, 100.0), (1_005_000, 100.5)]
        self.assertIsNone(M.markout_10s(series, fill(time=1_000_000)))

    def test_sell_side_sign(self):
        series = [(1_000_000, 100.0), (1_010_000, 99.0)]
        m = M.markout_10s(series, fill(time=1_000_000, dir="Open Short"))
        self.assertAlmostEqual(m, 100.0)


class TestNotionalWeighted(unittest.TestCase):
    def test_weighted_mean(self):
        # two buys: +100bp on $100 notional, -50bp on $300 notional
        fills = [fill(px="100", sz="1"),
                 fill(px="100", sz="3", time=1_792_816_800_001)]

        def price_fn(coin, t_ms):
            return 101.0 if t_ms == 1_792_816_800_000 + 60_000 else 99.5

        got = M.notional_weighted_markout(fills, price_fn, 60)
        self.assertAlmostEqual(got, (100 * 100 + -50 * 300) / 400)

    def test_no_covering_price_is_none(self):
        self.assertIsNone(
            M.notional_weighted_markout([fill()], lambda c, t: None, 60))


class TestPnlAndDrawdown(unittest.TestCase):
    def test_net_pnl_is_closed_minus_fee(self):
        self.assertAlmostEqual(
            M.net_pnl(fill(closedPnl="5.5", fee="0.5")), 5.0)

    def test_max_drawdown(self):
        curve = [(1, 10.0), (2, -4.0), (3, -8.0), (4, 5.0)]
        # cumulative: 10, 6, -2, 3 -> peak 10, trough -2 -> DD 12
        self.assertAlmostEqual(M.max_drawdown_usd(curve), 12.0)

    def test_max_drawdown_monotonic_gain_is_zero(self):
        self.assertAlmostEqual(
            M.max_drawdown_usd([(1, 1.0), (2, 2.0)]), 0.0)

    def test_score_wallet_aggregates(self):
        fills = [
            fill(px="100", sz="1", closedPnl="10", fee="1",
                 time=1_792_816_800_000),
            fill(px="100", sz="1", dir="Open Short", closedPnl="-4",
                 fee="1", time=1_792_816_800_001),
        ]
        s = M.score_wallet(
            fills,
            {60: flat_price(101.0), 600: flat_price(101.0),
             900: flat_price(101.0)})
        self.assertEqual(s["fills"], 2)
        self.assertAlmostEqual(s["net_pnl_usd"], 10 - 1 - 4 - 1)
        # buy +100bp, sell -100bp, equal notional -> 0
        self.assertAlmostEqual(s["markout_60s_bp"], 0.0)
        self.assertEqual(s["markout_60s_n"], 2)
        # cumulative PnL: 9, then 4 -> DD 5
        self.assertAlmostEqual(s["max_dd_usd"], 5.0)


class TestRanksAndSpearman(unittest.TestCase):
    def test_perfect_positive(self):
        self.assertAlmostEqual(P.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)

    def test_perfect_negative(self):
        self.assertAlmostEqual(P.spearman([1, 2, 3, 4], [40, 30, 20, 10]), -1.0)

    def test_ties_get_average_ranks(self):
        import numpy as np
        r = P.ranks([10.0, 20.0, 20.0, 30.0])
        self.assertTrue((r == np.array([1.0, 2.5, 2.5, 4.0])).all())

    def test_constant_input_is_nan(self):
        import math
        self.assertTrue(math.isnan(P.spearman([1, 1, 1], [1, 2, 3])))

    def test_known_mid_value(self):
        # x ranks 1,2,3,4 ; y ranks 1,3,2,4 -> rho = 0.8
        self.assertAlmostEqual(P.spearman([1, 2, 3, 4], [1, 3, 2, 4]), 0.8)


def _scores(markouts_w1, markouts_w2, fills=20):
    def mk(markouts):
        return {label: {"fills": fills, "markout_60s_bp": v,
                        "markout_600s_bp": v, "markout_900s_bp": v,
                        "net_pnl_usd": 0.0, "max_dd_usd": 0.0}
                for label, v in markouts.items()}
    return mk(markouts_w1), mk(markouts_w2)


class TestPersistence(unittest.TestCase):
    def test_pass_when_rho_above_gate_and_n_enough(self):
        labels = [f"w{i}" for i in range(10)]
        w1 = {l: float(i) for i, l in enumerate(labels)}
        w2 = {l: float(i) for i, l in enumerate(labels)}
        s1, s2 = _scores(w1, w2)
        res = P.persistence(s1, s2)
        self.assertEqual(res["verdict"], "PASS")
        self.assertAlmostEqual(res["rho"], 1.0)
        self.assertEqual(res["n"], 10)

    def test_fail_when_rho_below_gate(self):
        labels = [f"w{i}" for i in range(10)]
        w1 = {l: float(i) for i, l in enumerate(labels)}
        w2 = {l: float(9 - i) for i, l in enumerate(labels)}
        s1, s2 = _scores(w1, w2)
        res = P.persistence(s1, s2)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertAlmostEqual(res["rho"], -1.0)

    def test_inconclusive_when_too_few_wallets(self):
        w1 = {"a": 1.0, "b": 2.0, "c": 3.0}
        w2 = {"a": 1.0, "b": 2.0, "c": 3.0}
        s1, s2 = _scores(w1, w2)
        res = P.persistence(s1, s2)
        self.assertEqual(res["verdict"], "INCONCLUSIVE")
        self.assertEqual(res["n"], 3)

    def test_min_fills_filter(self):
        s1, s2 = _scores({"a": 1.0, "b": 2.0}, {"a": 1.0, "b": 2.0}, fills=20)
        s1["b"]["fills"] = 5  # below threshold in W1 only
        res = P.persistence(s1, s2)
        self.assertEqual(res["labels"], ["a"])

    def test_qualifying_uses_requested_horizon_not_60s(self):
        # Regression: W1 60s markouts can be entirely missing (1m
        # retention) while 900s markouts exist; the 900s test must
        # still qualify wallets on the 900s key.
        labels = [f"w{i}" for i in range(10)]
        w1 = {l: float(i) for i, l in enumerate(labels)}
        w2 = {l: float(i) for i, l in enumerate(labels)}
        s1, s2 = _scores(w1, w2)
        for s in (s1, s2):
            for label in labels:
                s[label]["markout_60s_bp"] = None
        res = P.persistence(s1, s2, horizon_s=900)
        self.assertEqual(res["verdict"], "PASS")
        self.assertEqual(res["n"], 10)
        res60 = P.persistence(s1, s2, horizon_s=60)
        self.assertEqual(res60["verdict"], "INCONCLUSIVE")
        self.assertEqual(res60["n"], 0)


class TestFetchHelpers(unittest.TestCase):
    def test_filter_window_bounds(self):
        fills = [fill(time=F.W1_START_MS - 1), fill(time=F.W1_START_MS),
                 fill(time=F.W1_END_MS - 1), fill(time=F.W1_END_MS)]
        kept = F.filter_fills_window(fills, F.W1_START_MS, F.W1_END_MS)
        self.assertEqual(len(kept), 2)

    def test_window_constants(self):
        self.assertEqual(F.W1_END_MS - F.W1_START_MS, 10 * 86_400_000)
        self.assertEqual(F.W2_END_MS - F.W2_START_MS, 10 * 86_400_000)
        self.assertEqual(F.W2_START_MS, F.W1_END_MS)
        # Exact ms, verified against `date -d` (UTC):
        # 2026-11-16 14:00, 2026-11-26 14:00, 2026-12-06 14:00.
        self.assertEqual(F.W1_START_MS, 1794837600000)
        self.assertEqual(F.W1_END_MS, 1795701600000)
        self.assertEqual(F.W2_END_MS, 1796565600000)

    def test_wallet_list_matches_paper_targets(self):
        self.assertEqual(len(F.WALLETS), 15)
        by_label = dict(F.WALLETS)
        self.assertEqual(by_label["Aaroh"],
                         "0x094833499583333b4294e61eb8efc20fcda97eb9")
        self.assertEqual(by_label["winning-fortunes"],
                         "0x00ae7dc3e9796260506afe8fdb0598c281f10776")


class _FakeResponse:
    def __init__(self, payload):
        self._body = json.dumps(payload).encode()

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class TestApiPostMocked(unittest.TestCase):
    def _patch_urlopen(self, side_effect):
        patcher = mock.patch(
            "strategies.markout_scorer.fetch.urllib.request.urlopen",
            side_effect=side_effect)
        self.addCleanup(patcher.stop)
        patcher.start()

    def test_retry_on_429_then_success(self):
        import urllib.error
        err = urllib.error.HTTPError("url", 429, "slow down", {}, None)
        self._patch_urlopen([err, _FakeResponse({"ok": True})])
        with mock.patch(
                "strategies.markout_scorer.fetch.time.sleep"):
            self.assertEqual(F.api_post({"type": "ping"}), {"ok": True})

    def test_fetch_wallet_fills_records_error(self):
        import urllib.error
        err = urllib.error.URLError("boom")
        self._patch_urlopen(err)
        with mock.patch(
                "strategies.markout_scorer.fetch.time.sleep"):
            res = F.fetch_wallet_fills("0xabc")
        self.assertEqual(res["fills"], [])
        self.assertIsNotNone(res["error"])

    def test_truncation_flag_at_cap(self):
        fills = [fill(time=F.W1_START_MS + 1000 + i)
                 for i in range(F.USER_FILLS_CAP)]
        self._patch_urlopen([_FakeResponse(fills)])
        with mock.patch(
                "strategies.markout_scorer.fetch.time.sleep"):
            res = F.fetch_wallet_fills("0xabc")
        self.assertTrue(res["truncated"])
        self.assertEqual(len(res["fills"]), F.USER_FILLS_CAP)


class TestCandleCache(unittest.TestCase):
    def test_price_at_uses_containing_candle_close(self):
        candles = [{"T": 1_000_000, "o": 1, "h": 1, "l": 1, "c": 100.0},
                   {"T": 1_060_000, "o": 1, "h": 1, "l": 1, "c": 101.0}]
        with mock.patch(
                "strategies.markout_scorer.fetch.fetch_candles",
                return_value=candles):
            cache = F.CandleCache(0, 2_000_000, interval="1m",
                                  now_ms=2_000_000)
            self.assertEqual(cache.price_at_ms("BTC", 1_030_000), 100.0)
            self.assertEqual(cache.price_at_ms("BTC", 1_060_000), 101.0)
            self.assertIsNone(cache.price_at_ms("BTC", 999_000))

    def test_gap_returns_none_not_stale_price(self):
        candles = [{"T": 1_000_000, "o": 1, "h": 1, "l": 1, "c": 100.0},
                   {"T": 1_180_000, "o": 1, "h": 1, "l": 1, "c": 102.0}]
        with mock.patch(
                "strategies.markout_scorer.fetch.fetch_candles",
                return_value=candles):
            cache = F.CandleCache(0, 2_000_000, interval="1m",
                                  now_ms=2_000_000)
            self.assertIsNone(cache.price_at_ms("BTC", 1_120_000))

    def test_servable_clamp_skips_unservable_range(self):
        # now far after end_ms: 1m retention (~4900 min) does not
        # reach start_ms, so nothing is fetched at all.
        with mock.patch(
                "strategies.markout_scorer.fetch.fetch_candles",
                return_value=[]) as fetch_mock:
            cache = F.CandleCache(0, 2_000_000, interval="1m",
                                  now_ms=10_000_000_000)
            self.assertIsNone(cache.price_at_ms("BTC", 1_000_000))
            fetch_mock.assert_not_called()

    def test_5m_interval_gap_uses_5m_bucket(self):
        candles = [{"T": 1_000_000, "o": 1, "h": 1, "l": 1, "c": 100.0},
                   {"T": 1_300_000, "o": 1, "h": 1, "l": 1, "c": 101.0}]
        with mock.patch(
                "strategies.markout_scorer.fetch.fetch_candles",
                return_value=candles):
            cache = F.CandleCache(0, 2_000_000, interval="5m",
                                  now_ms=2_000_000)
            self.assertEqual(cache.price_at_ms("BTC", 1_200_000), 100.0)
            self.assertEqual(cache.price_at_ms("BTC", 1_350_000), 101.0)
            # past the end of the last 5m candle -> gap, not stale
            self.assertIsNone(cache.price_at_ms("BTC", 1_650_000))


if __name__ == "__main__":
    unittest.main()
