"""Unit tests for markout_universe — no network.

All HTTP is mocked (``api_post`` and the leaderboard ``urlopen``
are stubbed). Run from the repo root::

    python3 -m unittest discover -s strategies/markout_universe -t .
"""

import json
import math
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))

from strategies.markout_scorer import persistence as P  # noqa: E402
from strategies.markout_universe import fetch as F  # noqa: E402
from strategies.markout_universe import score as S  # noqa: E402

DAY_MS = 24 * 3600 * 1000


def _fill(coin="BTC", px=100.0, sz=1.0, t=1_000_000, direction="Open Long",
          closed_pnl=0.0, fee=0.0, tid=None):
    f = {"coin": coin, "px": str(px), "sz": str(sz), "time": t,
         "dir": direction, "closedPnl": str(closed_pnl), "fee": str(fee),
         "side": "B" if "Long" in direction and direction.startswith("Open")
         else "A"}
    if tid is not None:
        f["tid"] = tid
    return f


class TestWindows(unittest.TestCase):
    def test_window_constants_match_calendar(self):
        # Windows verified against `date -d` (UTC) at authoring time;
        # recompute here so a typo in the ms constants fails loudly.
        def ms(iso):
            dt = datetime.strptime(iso, "%Y-%m-%d %H:%M").replace(
                tzinfo=timezone.utc)
            return int(dt.timestamp() * 1000)
        self.assertEqual(F.W1_START_MS, ms("2026-11-17 14:00"))
        self.assertEqual(F.W1_END_MS, ms("2026-11-27 14:00"))
        self.assertEqual(F.W2_START_MS, F.W1_END_MS)
        self.assertEqual(F.W2_END_MS, ms("2026-12-07 14:00"))
        self.assertEqual(F.W2_END_MS - F.W1_START_MS, 20 * DAY_MS)
        self.assertEqual(F.W1_END_MS - F.W1_START_MS, 10 * DAY_MS)

    def test_is_valid_address(self):
        self.assertTrue(F.is_valid_address(
            "0x" + "a" * 40))
        self.assertFalse(F.is_valid_address("0x123"))
        self.assertFalse(F.is_valid_address("not an address"))
        self.assertFalse(F.is_valid_address(None))


class TestVaultLoading(unittest.TestCase):
    def test_load_vault_wallets_skips_bad_rows(self):
        data = {"wallets": [
            {"label": "Good", "address": "0x" + "a" * 40},
            {"label": "Bad", "address": "0x123"},
            {"label": "NoAddr"},
            {"label": "Upper", "address": "0X" + "B" * 40},
        ]}
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                         delete=False) as fh:
            json.dump(data, fh)
            path = fh.name
        try:
            out = F.load_vault_wallets(path)
        finally:
            os.unlink(path)
        # "Upper" has 0X prefix (not 0x) so it is skipped too.
        self.assertEqual(out, [("Good", "0x" + "a" * 40)])

    def test_real_targets_file_loads_15_vaults(self):
        out = F.load_vault_wallets()
        self.assertEqual(len(out), 15)
        labels = {label for label, _ in out}
        self.assertIn("winning-fortunes", labels)
        self.assertIn("Aaroh", labels)


class TestLeaderboard(unittest.TestCase):
    def _row(self, addr, month_vlm, month_pnl=0.0, name=None):
        return {
            "ethAddress": addr,
            "accountValue": "1000000",
            "displayName": name,
            "windowPerformances": [
                ["day", {"pnl": "1", "roi": "0.01", "vlm": "10"}],
                ["month", {"pnl": str(month_pnl), "roi": "0.02",
                           "vlm": str(month_vlm)}],
            ],
        }

    def test_window_stats_parses_string_numbers(self):
        row = self._row("0x" + "a" * 40, 12345.5, month_pnl=-99.0)
        self.assertEqual(F.window_stats(row, "month"),
                         {"pnl": -99.0, "roi": 0.02, "vlm": 12345.5})
        self.assertEqual(F.window_stats(row, "week"), {})
        self.assertEqual(F.window_stats({}, "month"), {})

    def test_rank_by_month_volume_excludes_and_labels(self):
        a = "0x" + "a" * 40
        b = "0x" + "b" * 40
        c = "0x" + "c" * 40
        bad = "0x123"
        rows = [
            self._row(a, 100.0),
            self._row(b, 500.0, name="BigTrader"),
            self._row(c, 300.0),
            self._row(bad, 999999.0),  # bad address: skipped
            {"ethAddress": a, "windowPerformances": []},  # dup, no month
        ]
        out = F.rank_leaderboard_wallets(rows, top_n=10,
                                         exclude_addresses={a})
        self.assertEqual([addr for _, addr in out], [b, c])
        self.assertEqual(out[0][0], "BigTrader")
        self.assertTrue(out[1][0].startswith("LB#3 0xcccc"))

    def test_rank_top_n_limit(self):
        rows = [self._row("0x" + f"{i:040x}", float(i)) for i in range(5)]
        out = F.rank_leaderboard_wallets(rows, top_n=2)
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0][1], "0x" + f"{4:040x}")

    def test_fetch_leaderboard_rows_uses_injected_opener(self):
        payload = {"leaderboardRows": [
            self._row("0x" + "a" * 40, 10.0),
            "not a dict",
        ]}

        class Resp:
            def __init__(self, data):
                self._data = data

            def read(self):
                return json.dumps(self._data).encode()

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        rows = F.fetch_leaderboard_rows(
            urlopen=lambda req, timeout=None: Resp(payload))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["ethAddress"], "0x" + "a" * 40)

    def test_build_universe_with_injected_rows(self):
        rows = [self._row("0x" + f"{i:040x}", float(100 - i))
                for i in range(3)]
        uni = F.build_universe(top_leaderboard=2, leaderboard_rows=rows)
        self.assertEqual(len(uni["vaults"]), 15)
        self.assertEqual(len(uni["leaderboard"]), 2)
        self.assertEqual(len(uni["universe"]), 17)
        self.assertIsNone(uni["leaderboard_error"])


class TestFetchFillsPaged(unittest.TestCase):
    def test_basic_fetch_sorted_and_deduped(self):
        fills = [
            _fill(t=3000, tid="t3"),
            _fill(t=1000, tid="t1"),
            _fill(t=1000, tid="t1"),  # duplicate tid
            _fill(t=2000, tid="t2"),
        ]
        with mock.patch.object(F, "api_post", return_value=fills):
            res = F.fetch_fills_paged("0x" + "a" * 40, 0, 10 * DAY_MS)
        self.assertEqual([f["tid"] for f in res["fills"]],
                         ["t1", "t2", "t3"])
        self.assertEqual(res["meta"]["chunks"], 1)
        self.assertEqual(res["meta"]["subdivisions"], 0)
        self.assertEqual(res["meta"]["errors"], [])

    def test_subdivision_on_2000_cap(self):
        calls = []

        def stub(payload):
            calls.append((payload["startTime"], payload["endTime"]))
            lo, hi = payload["startTime"], payload["endTime"]
            if hi - lo == 10 * DAY_MS:
                return [_fill(t=lo + i, tid=f"cap-{i}")
                        for i in range(2000)]
            return [_fill(t=lo + 1, tid=f"{lo}-1"),
                    _fill(t=lo + 2, tid=f"{lo}-2")]

        with mock.patch.object(F, "api_post", side_effect=stub):
            res = F.fetch_fills_paged("0x" + "a" * 40, 0, 10 * DAY_MS)
        self.assertEqual(res["meta"]["subdivisions"], 1)
        self.assertEqual(len(res["fills"]), 4)
        self.assertEqual(len(calls), 3)  # 1 full chunk + 2 halves

    def test_chunk_error_recorded_and_run_continues(self):
        def stub(payload):
            raise RuntimeError("boom")

        with mock.patch.object(F, "api_post", side_effect=stub):
            res = F.fetch_fills_paged("0x" + "a" * 40, 0, 10 * DAY_MS)
        self.assertEqual(res["fills"], [])
        self.assertEqual(len(res["meta"]["errors"]), 1)
        self.assertIn("RuntimeError", res["meta"]["errors"][0])

    def test_timebox_stops_fetch(self):
        with mock.patch.object(F, "api_post",
                               return_value=[]) as stub:
            res = F.fetch_fills_paged("0x" + "a" * 40, 0, 20 * DAY_MS,
                                      deadline=0.0)  # already past
        self.assertTrue(res["meta"]["timed_out"])
        stub.assert_not_called()

    def test_fetch_wallet_fills_wraps_unexpected_error(self):
        with mock.patch.object(
                F, "fetch_fills_paged",
                side_effect=ValueError("bad")):
            res = F.fetch_wallet_fills("0x" + "a" * 40)
        self.assertEqual(res["fills"], [])
        self.assertIn("ValueError", res["error"])

    def test_fetch_universe_fills_marks_unattempted_on_timebox(self):
        universe = [("A", "0x" + "a" * 40), ("B", "0x" + "b" * 40)]
        with mock.patch.object(
                F, "fetch_wallet_fills",
                return_value={"fills": [], "error": None,
                              "meta": {"chunks": 0, "subdivisions": 0,
                                       "truncated_chunks": [],
                                       "errors": [], "timed_out": False}}):
            out = F.fetch_universe_fills(universe, deadline=0.0)
        self.assertEqual(out["A"]["error"], "not_attempted (timebox)")
        self.assertEqual(out["B"]["error"], "not_attempted (timebox)")


class TestScoring(unittest.TestCase):
    def _price_fn(self, mapping):
        # mapping: (coin, t_ms) -> price; default None (no coverage).
        def fn(coin, t_ms):
            return mapping.get((coin, t_ms))
        return fn

    def test_score_wallet_markout_pnl_and_dd(self):
        # Buy 2 @100, price +1% at t+10min -> +100bp.
        # Sell 1 @100 (Open Short), price +2% at t+10min -> -200bp.
        # Weighted mean over notional 200 / 100: (100*200 - 200*100)/300 = 0.
        fills = [
            _fill(px=100.0, sz=2.0, t=1_000_000, direction="Open Long",
                  closed_pnl=5.0, fee=0.5, tid="1"),
            _fill(px=100.0, sz=1.0, t=2_000_000, direction="Open Short",
                  closed_pnl=-2.0, fee=0.25, tid="2"),
        ]
        price_fns = {
            600: self._price_fn({("BTC", 1_600_000): 101.0,
                                 ("BTC", 2_600_000): 102.0}),
            900: self._price_fn({("BTC", 1_900_000): 101.0,
                                 ("BTC", 2_900_000): 102.0}),
            3600: self._price_fn({("BTC", 4_600_000): 101.0,
                                  ("BTC", 5_600_000): 102.0}),
        }
        s = S.score_wallet(fills, price_fns)
        self.assertEqual(s["fills"], 2)
        self.assertAlmostEqual(s["markout_600s_bp"], 0.0)
        self.assertEqual(s["markout_600s_n"], 2)
        self.assertAlmostEqual(s["markout_900s_bp"], 0.0)
        self.assertAlmostEqual(s["markout_3600s_bp"], 0.0)
        self.assertAlmostEqual(s["net_pnl_usd"], 2.25)  # 4.5 + (-2.25)
        # Cumulative curve 4.5 -> 2.25: peak 4.5, worst drawdown 2.25.
        self.assertAlmostEqual(s["max_dd_usd"], 2.25)

    def test_score_wallet_no_price_coverage(self):
        fills = [_fill(t=1_000_000, closed_pnl=3.0, fee=1.0, tid="1")]
        price_fns = {h: self._price_fn({}) for h in S.HORIZONS_S}
        s = S.score_wallet(fills, price_fns)
        for h in S.HORIZONS_S:
            self.assertIsNone(s[f"markout_{h}s_bp"])
            self.assertEqual(s[f"markout_{h}s_n"], 0)
        self.assertAlmostEqual(s["net_pnl_usd"], 2.0)

    def test_horizons_are_600_900_3600(self):
        self.assertEqual(S.HORIZONS_S, (600, 900, 3600))


class TestProxyValidation(unittest.TestCase):
    def test_identical_grids_agree_perfectly(self):
        # Same price function for both grids -> rho 1.0 at both levels.
        prices = {("BTC", 1_600_000): 101.0, ("BTC", 2_600_000): 99.0,
                  ("BTC", 3_600_000): 102.0, ("BTC", 4_600_000): 98.0}
        fn = lambda coin, t: prices.get((coin, t))  # noqa: E731
        wallet_fills = {
            "W1": [_fill(px=100.0, sz=1.0, t=1_000_000,
                         direction="Open Long", tid="a"),
                   _fill(px=100.0, sz=1.0, t=2_000_000,
                         direction="Open Long", tid="b")],
            "W2": [_fill(px=100.0, sz=1.0, t=3_000_000,
                         direction="Open Long", tid="c"),
                   _fill(px=100.0, sz=1.0, t=4_000_000,
                         direction="Open Short", tid="d")],
        }
        val = S.validate_proxy(wallet_fills, fn, fn, horizon_s=600)
        self.assertEqual(val["n_wallets"], 2)
        self.assertEqual(val["n_fills"], 4)
        self.assertAlmostEqual(val["rho_wallet"], 1.0)
        self.assertAlmostEqual(val["rho_fill"], 1.0)

    def test_no_overlap_reports_n_zero_and_nan(self):
        fn_none = lambda coin, t: None  # noqa: E731
        val = S.validate_proxy({"W": [_fill(t=1_000_000, tid="a")]},
                               fn_none, fn_none, horizon_s=600)
        self.assertEqual(val["n_wallets"], 0)
        self.assertEqual(val["n_fills"], 0)
        self.assertTrue(math.isnan(val["rho_wallet"]))
        self.assertTrue(math.isnan(val["rho_fill"]))


class TestPersistenceReuse(unittest.TestCase):
    def _scores(self, values):
        return {f"W{i}": {"fills": 20, f"markout_600s_bp": v,
                           "markout_600s_n": 15}
                for i, v in enumerate(values)}

    def test_persistence_verdicts(self):
        w1 = self._scores([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        w2 = self._scores([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        res = P.persistence(w1, w2, horizon_s=600)
        self.assertAlmostEqual(res["rho"], 1.0)
        self.assertEqual(res["n"], 8)
        self.assertEqual(res["verdict"], "PASS")
        w2_rev = self._scores([8.0, 7.0, 6.0, 5.0, 4.0, 3.0, 2.0, 1.0])
        res = P.persistence(w1, w2_rev, horizon_s=600)
        self.assertAlmostEqual(res["rho"], -1.0)
        self.assertEqual(res["verdict"], "FAIL")
        # Fewer than 8 qualifying wallets -> INCONCLUSIVE.
        res = P.persistence(self._scores([1.0, 2.0]),
                            self._scores([2.0, 1.0]), horizon_s=600)
        self.assertEqual(res["verdict"], "INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main()
