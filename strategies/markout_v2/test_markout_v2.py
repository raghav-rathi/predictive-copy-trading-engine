"""Unit tests for markout_v2 (batch 60). No network: every price
lookup is synthetic or a local archive file in a temp dir; the
live Hyperliquid endpoints are never called.

Run from the repo root::

    python3 -m unittest discover -s strategies/markout_v2 -t .
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.markout_v2 import archive as ARC  # noqa: E402
from strategies.markout_v2 import markout as M  # noqa: E402
from strategies.markout_v2 import persistence as P  # noqa: E402
from strategies.markout_v2 import run_markout_v2 as RUN  # noqa: E402


def _fill(coin="BTC", time_ms=1796633040000, px="100.0", sz="1.0",
          direction="Open Long", side="B"):
    return {"coin": coin, "time": time_ms, "px": px, "sz": sz,
            "dir": direction, "side": side, "closedPnl": "0",
            "fee": "0"}


def _price_grid(prices: dict):
    """price_at_ms callable from {(coin, t_ms): price}."""
    def lookup(coin, t_ms):
        return prices.get((coin, t_ms))
    return lookup


class TestArchiveLookup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        # Synthetic archive: BTC bars every 60s from T=1_000_000,
        # one 60s gap (missing bar at T=1_180_000).
        rows = []
        t = 1_000_000
        for i in range(10):
            if i == 3:
                t += 60_000  # skip one bar -> gap
            rows.append({"T": t, "o": 100.0 + i, "h": 101.0 + i,
                         "l": 99.0 + i, "c": 100.0 + i})
            t += 60_000
        with open(self.dir / "BTC_1m.ndjson", "w") as fh:
            for row in rows:
                fh.write(json.dumps(row) + "\n")
            fh.write('{"T": "not-a-number", "c": 1}\n')  # malformed: skipped
            fh.write("\n")
        self._orig_dir = ARC.ARCHIVE_DIR
        ARC.ARCHIVE_DIR = self.dir

    def tearDown(self):
        ARC.ARCHIVE_DIR = self._orig_dir
        self.tmp.cleanup()

    def test_load_archive_bars_skips_malformed(self):
        bars = ARC.load_archive_bars("BTC")
        self.assertEqual(len(bars), 10)
        self.assertEqual(bars[0]["T"], 1_000_000)
        self.assertEqual(bars[-1]["c"], 109.0)

    def test_load_missing_coin_is_empty(self):
        self.assertEqual(ARC.load_archive_bars("DOGE"), [])

    def test_contiguity_counts_gap(self):
        bars = ARC.load_archive_bars("BTC")
        cont = ARC.check_contiguity(bars)
        self.assertEqual(cont["n_bars"], 10)
        self.assertEqual(cont["n_gaps"], 1)
        self.assertEqual(cont["gaps"][0][2], 1)  # one missing minute

    def test_price_at_ms_same_convention_as_cache(self):
        lookup = ARC.ArchiveLookup(coins=("BTC",))
        # Bar T=1_000_000 covers [1_000_000, 1_060_000): a query
        # inside that minute returns its close; a query in the
        # gap minute returns None (no stale price).
        self.assertEqual(lookup.price_at_ms("BTC", 1_030_000), 100.0)
        self.assertIsNone(lookup.price_at_ms("BTC", 1_200_000))
        self.assertIsNone(lookup.price_at_ms("BTC", 999_999))
        self.assertIsNone(lookup.price_at_ms("ETH", 1_030_000))

    def test_span_and_counts(self):
        lookup = ARC.ArchiveLookup(coins=("BTC",))
        self.assertEqual(lookup.n_bars("BTC"), 10)
        first, last = lookup.span_ms("BTC")
        self.assertEqual(first, 1_000_000)
        self.assertEqual(last, 1_600_000)


class TestCombined60sLookup(unittest.TestCase):
    def test_archive_first_then_live_fallback(self):
        archive = ARC.ArchiveLookup(coins=())
        archive._times = {"BTC": [1_000_000]}
        archive._closes = {"BTC": [100.0]}

        class Live:
            def price_at_ms(self, coin, t_ms):
                return 200.0 if coin == "SOL" else None

        lookup = RUN.make_60s_lookup(archive, Live())
        self.assertEqual(lookup("BTC", 1_030_000), 100.0)  # archive wins
        self.assertEqual(lookup("SOL", 1_030_000), 200.0)  # live fallback
        self.assertIsNone(lookup("BTC", 9_999_999))  # archive miss -> live None
        self.assertIsNone(lookup("DOGE", 1_030_000))  # neither source

    def test_archive_miss_falls_through_to_live(self):
        archive = ARC.ArchiveLookup(coins=())
        archive._times = {"BTC": [1_000_000]}
        archive._closes = {"BTC": [100.0]}

        class Live:
            def price_at_ms(self, coin, t_ms):
                return 150.0

        lookup = RUN.make_60s_lookup(archive, Live())
        # t outside the archived span: archive returns None, live serves.
        self.assertEqual(lookup("BTC", 5_000_000), 150.0)


class TestDirFirstSigning(unittest.TestCase):
    def test_side_a_is_a_sell_not_a_buy(self):
        # Batch-57 lesson: side "A" is the ask side (a sell).
        # A fill with dir "Open Short" and side "A" must sign -1,
        # even though a naive side-only reader might call "A" a buy.
        fill = _fill(direction="Open Short", side="A")
        self.assertEqual(M.side_sign(fill), -1)
        fill = _fill(direction="Close Long", side="A")
        self.assertEqual(M.side_sign(fill), -1)
        fill = _fill(direction="Open Long", side="B")
        self.assertEqual(M.side_sign(fill), 1)
        fill = _fill(direction="Close Short", side="B")
        self.assertEqual(M.side_sign(fill), 1)

    def test_signed_markout_bp_uses_dir_first(self):
        # Buy at 100, price 101 at +60s -> +100bp.
        prices = {("BTC", 1796633040000 + 60_000): 101.0}
        m = M.signed_markout_bp(_fill(px="100.0"), _price_grid(prices), 60)
        self.assertAlmostEqual(m, 100.0)
        # Same fill signed as a sell (dir Open Short) -> -100bp.
        prices = {("BTC", 1796633040000 + 60_000): 101.0}
        m = M.signed_markout_bp(
            _fill(px="100.0", direction="Open Short", side="A"),
            _price_grid(prices), 60)
        self.assertAlmostEqual(m, -100.0)

    def test_missing_price_is_none_not_zero(self):
        m = M.signed_markout_bp(_fill(), _price_grid({}), 60)
        self.assertIsNone(m)


class TestScoreWallet(unittest.TestCase):
    def test_score_wallet_counts_coverage_per_horizon(self):
        t0 = 1796633040000
        fills = [_fill(time_ms=t0, px="100.0"),
                 _fill(time_ms=t0 + 60_000, px="100.0",
                       direction="Open Short", side="A")]
        # 60s prices exist for both fills; 600s price only for the first.
        prices = {
            ("BTC", t0 + 60_000): 101.0,
            ("BTC", t0 + 120_000): 99.0,
            ("BTC", t0 + 600_000): 102.0,
        }
        out = M.score_wallet(fills, _price_grid(prices))
        self.assertEqual(out["fills"], 2)
        self.assertEqual(out["markout_60s_n"], 2)
        self.assertEqual(out["markout_600s_n"], 1)
        # First fill: buy, +100bp at 60s. Second: sell at 100, price
        # 99 at +60s -> +100bp. Notional-weighted mean = +100bp.
        self.assertAlmostEqual(out["markout_60s_bp"], 100.0)

    def test_rank_wallets_requires_min_fills(self):
        scores = {
            "a": {"fills": 12, "markout_60s_bp": 5.0},
            "b": {"fills": 9, "markout_60s_bp": 9.0},
            "c": {"fills": 20, "markout_60s_bp": None},
        }
        ranked = M.rank_wallets(scores, horizon_s=60)
        self.assertEqual([label for label, _ in ranked], ["a"])


class TestPersistence(unittest.TestCase):
    def _scores(self, values):
        return {label: {"fills": 20, f"markout_60s_bp": v,
                        "markout_300s_bp": v, "markout_600s_bp": v}
                for label, v in values.items()}

    def test_perfect_rank_agreement_passes(self):
        w1 = self._scores({f"w{i}": float(i) for i in range(10)})
        w2 = self._scores({f"w{i}": float(i) for i in range(10)})
        res = P.persistence(w1, w2, horizon_s=60)
        self.assertAlmostEqual(res["rho"], 1.0)
        self.assertEqual(res["n"], 10)
        self.assertEqual(res["verdict"], "PASS")

    def test_reversed_ranks_fail(self):
        w1 = self._scores({f"w{i}": float(i) for i in range(10)})
        w2 = self._scores({f"w{i}": float(9 - i) for i in range(10)})
        res = P.persistence(w1, w2, horizon_s=60)
        self.assertAlmostEqual(res["rho"], -1.0)
        self.assertEqual(res["verdict"], "FAIL")

    def test_too_few_wallets_is_inconclusive(self):
        w1 = self._scores({"a": 1.0, "b": 2.0})
        w2 = self._scores({"a": 1.0, "b": 2.0})
        res = P.persistence(w1, w2, horizon_s=60)
        self.assertEqual(res["verdict"], "INCONCLUSIVE")

    def test_empty_windows_are_inconclusive(self):
        res = P.persistence({}, {}, horizon_s=60)
        self.assertEqual(res["verdict"], "INCONCLUSIVE")
        self.assertEqual(res["n"], 0)

    def test_persistence_all_covers_three_horizons(self):
        w1 = self._scores({f"w{i}": float(i) for i in range(10)})
        w2 = self._scores({f"w{i}": float(i) for i in range(10)})
        out = P.persistence_all(w1, w2)
        self.assertEqual(set(out), {60, 300, 600})
        self.assertTrue(all(r["verdict"] == "PASS" for r in out.values()))


class TestCoverageHelper(unittest.TestCase):
    def test_coverage_counts(self):
        scores = {
            "a": {"fills": 10, "markout_60s_n": 8},
            "b": {"fills": 5, "markout_60s_n": 0},
        }
        cov = RUN._coverage(scores, 60)
        self.assertEqual(cov["fills_total"], 15)
        self.assertEqual(cov["fills_measured"], 8)
        self.assertAlmostEqual(cov["coverage"], 8 / 15)

    def test_coverage_empty_is_zero(self):
        cov = RUN._coverage({}, 60)
        self.assertEqual(cov["coverage"], 0.0)


class TestResilientShim(unittest.TestCase):
    def test_curl_api_post_parses_response(self):
        from unittest import mock
        from strategies.markout_v2 import resilient as RES

        body = json.dumps([{"a": 1}]).encode()
        fake_proc = mock.Mock()
        fake_proc.returncode = 0
        fake_proc.stdout = body + b"\n200"
        fake_proc.stderr = b""
        with mock.patch("subprocess.run",
                        return_value=fake_proc) as run:
            out = RES.curl_api_post({"type": "ping"}, timeout_s=5)
        self.assertEqual(out, [{"a": 1}])
        argv = run.call_args[0][0]
        self.assertEqual(argv[0], "curl")
        self.assertIn("https://api.hyperliquid.xyz/info", argv)
        # Payload goes on stdin, never in the argv (no shell).
        self.assertNotIn("ping", " ".join(argv))

    def test_curl_api_post_rejects_non_200(self):
        from unittest import mock
        from strategies.markout_v2 import resilient as RES

        fake_proc = mock.Mock()
        fake_proc.returncode = 0
        fake_proc.stdout = b"oops\n429"
        fake_proc.stderr = b""
        with mock.patch("subprocess.run", return_value=fake_proc):
            with self.assertRaises(ValueError):
                RES.curl_api_post({"type": "ping"}, timeout_s=5)

    def test_retrying_api_post_retries_truncation(self):
        from strategies.markout_v2 import resilient as RES

        calls = {"n": 0}

        def flaky(payload):
            calls["n"] += 1
            if calls["n"] < 3:
                raise ConnectionError("curl exit 18: transfer closed")
            return {"ok": True}

        orig = RES.curl_api_post
        RES.curl_api_post = flaky
        try:
            out = RES.retrying_api_post({"type": "ping"},
                                        max_attempts=3, base_delay=0.01)
        finally:
            RES.curl_api_post = orig
        self.assertEqual(out, {"ok": True})
        self.assertEqual(calls["n"], 3)

    def test_retrying_api_post_raises_after_exhaustion(self):
        from strategies.markout_v2 import resilient as RES

        def always_fail(payload):
            raise RuntimeError("boom")

        orig = RES.curl_api_post
        RES.curl_api_post = always_fail
        try:
            with self.assertRaises(RuntimeError):
                RES.retrying_api_post({"type": "ping"},
                                      max_attempts=2, base_delay=0.01)
        finally:
            RES.curl_api_post = orig

    def test_validate_cached_rows(self):
        from strategies.markout_v2 import resilient as RES

        good = [{"ethAddress": "0x" + "a" * 40,
                 "windowPerformances": []}
                for _ in range(RES.CACHED_LEADERBOARD_MIN_ROWS)]
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                        delete=False) as fh:
            json.dump(good, fh)
            path = fh.name
        self.assertEqual(len(RES._validate_cached_rows(path)),
                         RES.CACHED_LEADERBOARD_MIN_ROWS)
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                        delete=False) as fh:
            json.dump(good[:10], fh)
            small_path = fh.name
        self.assertIsNone(RES._validate_cached_rows(small_path))
        self.assertIsNone(RES._validate_cached_rows("/no/such/file.json"))

    def test_attempt_quality_bar(self):
        from strategies.markout_v2 import resilient as RES

        good = {"universe": {"leaderboard_fetched": 80},
                "total_fills_w1": 30_000, "total_fills_w2": 40_000}
        self.assertTrue(RES.attempt_quality(good))
        bad_lb = {"universe": {"leaderboard_fetched": 0},
                  "total_fills_w1": 30_000, "total_fills_w2": 40_000}
        self.assertFalse(RES.attempt_quality(bad_lb))
        bad_fills = {"universe": {"leaderboard_fetched": 80},
                     "total_fills_w1": 100, "total_fills_w2": 200}
        self.assertFalse(RES.attempt_quality(bad_fills))
        self.assertGreater(RES.attempt_score(good),
                           RES.attempt_score(bad_fills))

    def test_build_universe_falls_back_to_cache(self):
        from strategies.markout_v2 import resilient as RES
        from strategies.markout_universe import fetch as FU

        rows = [{"ethAddress": "0x" + format(i, "040x"),
                 "displayName": None,
                 "windowPerformances": [
                     ["month", {"pnl": "0", "roi": "0",
                                "vlm": str(1_000_000 - i)}]]}
                for i in range(RES.CACHED_LEADERBOARD_MIN_ROWS)]
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                        delete=False) as fh:
            json.dump(rows, fh)
            path = fh.name
        orig_build = FU.build_universe
        orig_curl_lb = RES.fetch_leaderboard_rows_curl
        FU.build_universe = lambda top_leaderboard=80: {
            "vaults": FU.load_vault_wallets(), "leaderboard": [],
            "universe": FU.load_vault_wallets(),
            "leaderboard_error": "IncompleteRead: boom"}
        # Force the live-via-curl step to fail too, so the cache
        # fallback is the path under test.
        RES.fetch_leaderboard_rows_curl = lambda *a, **k: (_ for _ in ()).throw(
            ConnectionError("curl failed (test)"))
        try:
            info = RES.build_universe_with_retries(
                top_leaderboard=5, attempts=1, cached_rows_path=path)
        finally:
            FU.build_universe = orig_build
            RES.fetch_leaderboard_rows_curl = orig_curl_lb
        self.assertEqual(len(info["leaderboard"]), 5)
        self.assertIn("cache:", info["leaderboard_source"])
        self.assertEqual(len(info["universe"]), 15 + 5)


class TestResilientFetching(unittest.TestCase):
    def test_split_on_error_recovers_all_fills(self):
        import http.client
        from strategies.markout_v2 import resilient as RES

        day = 24 * 3600 * 1000
        start = 1795096800000
        # 240 fills, one per hour over 10 days.
        fills = [{"tid": f"t{i}", "coin": "BTC", "time": start + i * 3600 * 1000,
                  "px": "100.0", "sz": "1.0", "dir": "Open Long"}
                 for i in range(240)]

        def fake_api_post(payload):
            lo, hi = payload["startTime"], payload["endTime"]
            if hi - lo > 2 * day:
                raise http.client.IncompleteRead(b"x" * 10, 5)
            return [f for f in fills if lo <= f["time"] < hi]

        orig = RES.retrying_api_post
        RES.retrying_api_post = fake_api_post
        try:
            res = RES.fetch_fills_resilient(
                "0x" + "a" * 40, start, start + 10 * day)
        finally:
            RES.retrying_api_post = orig
        self.assertEqual(len(res["fills"]), 240)
        self.assertGreater(res["meta"]["error_splits"], 0)
        self.assertEqual(res["meta"]["errors"], [])
        self.assertEqual(res["meta"]["truncated_chunks"], [])
        times = [f["time"] for f in res["fills"]]
        self.assertEqual(times, sorted(times))

    def test_cap_subdivision_still_applies(self):
        from strategies.markout_v2 import resilient as RES

        day = 24 * 3600 * 1000
        start = 1795096800000
        # 2,500 fills in one day: the 10-day chunk returns the 2,000
        # cap and must subdivide (no transport errors here).
        fills = [{"tid": f"t{i}", "coin": "BTC",
                  "time": start + (i % 240) * 3600 * 1000,
                  "px": "100.0", "sz": "1.0", "dir": "Open Long"}
                 for i in range(2500)]

        def fake_api_post(payload):
            lo, hi = payload["startTime"], payload["endTime"]
            got = [f for f in fills if lo <= f["time"] < hi]
            return got[:2000]

        orig = RES.retrying_api_post
        RES.retrying_api_post = fake_api_post
        try:
            res = RES.fetch_fills_resilient(
                "0x" + "a" * 40, start, start + 10 * day)
        finally:
            RES.retrying_api_post = orig
        self.assertEqual(len(res["fills"]), 2500)  # all tids recovered
        self.assertGreater(res["meta"]["subdivisions"], 0)

    def test_per_wallet_budget_caps_one_wallet(self):
        import time
        from strategies.markout_v2 import resilient as RES

        day = 24 * 3600 * 1000
        start = 1795096800000
        seen_deadlines = []

        def fake_wallet(address, lo, hi, deadline):
            seen_deadlines.append(deadline)
            return {"fills": [], "meta": {"chunks": 1, "subdivisions": 0,
                                           "error_splits": 0,
                                           "truncated_chunks": [],
                                           "errors": [],
                                           "timed_out": False}}

        orig_fetch = RES.fetch_wallet_fills_resilient
        orig_budget = RES.PER_WALLET_BUDGET_S
        RES.fetch_wallet_fills_resilient = fake_wallet
        RES.PER_WALLET_BUDGET_S = 120
        try:
            now = time.monotonic()
            res = RES.fetch_universe_fills_resilient(
                [("w1", "0x" + "a" * 40), ("w2", "0x" + "b" * 40)],
                start, start + 10 * day,
                deadline=now + 10_000)
        finally:
            RES.fetch_wallet_fills_resilient = orig_fetch
            RES.PER_WALLET_BUDGET_S = orig_budget
        self.assertEqual(len(seen_deadlines), 2)
        for d in seen_deadlines:
            # Each wallet's deadline is at most now + the per-wallet
            # budget, even though the global deadline is far away.
            self.assertLessEqual(d, now + 121)

    def test_small_chunk_candle_cache(self):
        import http.client
        from strategies.markout_scorer import fetch as FS
        from strategies.markout_v2 import resilient as RES

        # Synthetic 1m candles: one per minute for 3 days from T0.
        t0 = 1796400000000
        bars = {}
        for i in range(3 * 24 * 60):
            t = t0 + i * 60_000
            bars[t] = {"T": t, "o": 100.0, "h": 101.0,
                       "l": 99.0, "c": 100.0 + (i % 10)}
        calls = {"n": 0, "max_span_bars": 0}

        def fake_fetch_candles(coin, start_ms, end_ms, interval="1m"):
            calls["n"] += 1
            span_bars = (end_ms - start_ms) // 60_000
            calls["max_span_bars"] = max(calls["max_span_bars"], span_bars)
            if span_bars > 500:
                raise http.client.IncompleteRead(b"x" * 10, 5)
            return [bars[t] for t in sorted(bars)
                    if start_ms <= t < end_ms]

        orig = FS.fetch_candles
        FS.fetch_candles = fake_fetch_candles
        try:
            now_ms = t0 + 3 * 24 * 3600 * 1000
            cache = RES.SmallChunkCandleCache(
                t0, now_ms, interval="1m", now_ms=now_ms)
            # Servable window is now - 4900min, which covers all of
            # [t0, now_ms) here (3 days < 4900 min).
            price = cache.price_at_ms("BTC", t0 + 100 * 60_000 + 30_000)
            self.assertEqual(price, 100.0 + (100 % 10))
            self.assertEqual(cache.fetch_errors, {})
            self.assertEqual(cache.coins_fetched(), ["BTC"])
            # No single request exceeded the 1,000-bar chunk size.
            self.assertLessEqual(calls["max_span_bars"],
                                 RES.CANDLES_PER_CHUNK)
        finally:
            FS.fetch_candles = orig

    def test_small_chunk_cache_gap_returns_none(self):
        from strategies.markout_scorer import fetch as FS
        from strategies.markout_v2 import resilient as RES

        t0 = 1796400000000

        def fake_fetch_candles(coin, start_ms, end_ms, interval="1m"):
            return []  # nothing servable

        orig = FS.fetch_candles
        FS.fetch_candles = fake_fetch_candles
        try:
            now_ms = t0 + 3 * 24 * 3600 * 1000
            cache = RES.SmallChunkCandleCache(
                t0, now_ms, interval="1m", now_ms=now_ms)
            self.assertIsNone(cache.price_at_ms("BTC", t0 + 60_000))
        finally:
            FS.fetch_candles = orig


class TestWindowConstants(unittest.TestCase):
    def test_windows_are_adjacent_10_day_pairs(self):
        self.assertEqual(RUN.W1_END_MS, RUN.W2_START_MS)
        self.assertEqual(RUN.W1_END_MS - RUN.W1_START_MS,
                         10 * 24 * 3600 * 1000)
        self.assertEqual(RUN.W2_END_MS - RUN.W2_START_MS,
                         10 * 24 * 3600 * 1000)
        self.assertEqual(RUN.W2_END_MS, 1796824800000)  # Dec 9 14:00 UTC

    def test_replication_split_is_inside_archive_span(self):
        # Archive starts Dec 5 03:28 UTC; R1 starts there, R2 ends
        # at the window end, and the split is the span midpoint.
        self.assertEqual(RUN.R1_START_MS, 1796441280000)
        self.assertEqual(RUN.R1_END_MS, RUN.R2_START_MS)
        self.assertEqual(RUN.R2_END_MS, RUN.W2_END_MS)
        self.assertEqual(RUN.R1_END_MS - RUN.R1_START_MS,
                         RUN.R2_END_MS - RUN.R2_START_MS)


if __name__ == "__main__":
    unittest.main()
