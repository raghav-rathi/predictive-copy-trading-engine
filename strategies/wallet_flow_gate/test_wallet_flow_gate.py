"""Unit tests for wallet_flow_gate — synthetic data only.

No network, no live fills, no disk reads of real data: every test
builds its own fills / frames in memory. Must pass with HOME pointed
at an empty directory.
"""

import math
import unittest
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from strategies.wallet_flow_gate import flow, gate


def _ms(iso: str) -> int:
    return int(datetime.fromisoformat(iso).replace(
        tzinfo=timezone.utc).timestamp() * 1000)


def _fill(coin, px, sz, time_ms, dir_=None, side=None, tid=None):
    f = {"coin": coin, "px": str(px), "sz": str(sz), "time": str(time_ms)}
    if dir_ is not None:
        f["dir"] = dir_
    if side is not None:
        f["side"] = side
    if tid is not None:
        f["tid"] = tid
    return f


class TestSigning(unittest.TestCase):
    def test_dir_first_beats_side(self):
        # Batch-57 lesson: side "A" = ask / taker-sell. A fill whose
        # dir says "Open Long" (buy) but whose side is "A" is a BUY:
        # dir wins over side.
        signed, sign = flow.signed_notional(
            _fill("BTC", 100, 2, 0, dir_="Open Long", side="A"))
        self.assertEqual(sign, 1)
        self.assertEqual(signed, 200.0)
        signed, sign = flow.signed_notional(
            _fill("BTC", 100, 2, 0, dir_="Close Long", side="B"))
        self.assertEqual(sign, -1)
        self.assertEqual(signed, -200.0)
        signed, sign = flow.signed_notional(
            _fill("BTC", 100, 2, 0, dir_="Open Short", side="B"))
        self.assertEqual(sign, -1)
        signed, sign = flow.signed_notional(
            _fill("BTC", 100, 2, 0, dir_="Close Short", side="A"))
        self.assertEqual(sign, 1)

    def test_side_fallback_when_no_dir(self):
        signed, sign = flow.signed_notional(
            _fill("BTC", 50, 4, 0, side="B"))
        self.assertEqual((signed, sign), (200.0, 1))
        signed, sign = flow.signed_notional(
            _fill("BTC", 50, 4, 0, side="A"))
        self.assertEqual((signed, sign), (-200.0, -1))

    def test_unreadable_direction_contributes_nothing(self):
        signed, sign = flow.signed_notional(_fill("BTC", 50, 4, 0))
        self.assertEqual((signed, sign), (0.0, 0))
        signed, sign = flow.signed_notional(
            _fill("BTC", 50, 4, 0, dir_="Liquidation", side="X"))
        self.assertEqual((signed, sign), (0.0, 0))

    def test_flip_dir_signs_as_net_position_change(self):
        # "Long > Short" flips long to short: net effect is a sell.
        _, sign = flow.signed_notional(
            _fill("BTC", 50, 4, 0, dir_="Long > Short"))
        self.assertEqual(sign, -1)
        _, sign = flow.signed_notional(
            _fill("BTC", 50, 4, 0, dir_="Short > Long"))
        self.assertEqual(sign, 1)


class TestDailyFlows(unittest.TestCase):
    def test_aggregation_across_wallets_and_days(self):
        d1 = _ms("2026-03-15T10:00:00")
        d2 = _ms("2026-03-16T10:00:00")
        fills = {
            "w1": {"fills": [
                _fill("BTC", 100, 1, d1, dir_="Open Long"),   # +100
                _fill("BTC", 100, 2, d1, dir_="Open Short"),  # -200
                _fill("ETH", 10, 5, d1, dir_="Open Long"),    # +50
                _fill("SOL", 5, 5, d1, dir_="Open Long"),     # untracked
            ]},
            "w2": {"fills": [
                _fill("BTC", 100, 3, d2, dir_="Close Short"),  # +300
                _fill("BTC", 100, 1, d2, side="A"),            # -100 (side fb)
                _fill("ETH", 10, 1, d2),                       # unsigned
            ]},
        }
        flows, counts, stats = flow.daily_flows(
            fills, start_ms=_ms("2026-03-15T00:00:00"),
            end_ms=_ms("2026-03-17T00:00:00"))
        self.assertEqual(flows.loc["2026-03-15", "BTC"], -100.0)
        self.assertEqual(flows.loc["2026-03-15", "ETH"], 50.0)
        self.assertEqual(flows.loc["2026-03-15", "HYPE"], 0.0)
        self.assertEqual(flows.loc["2026-03-16", "BTC"], 200.0)
        self.assertEqual(flows.loc["2026-03-16", "ETH"], 0.0)
        self.assertEqual(counts.loc["2026-03-15", "BTC"], 2)
        self.assertEqual(counts.loc["2026-03-16", "BTC"], 2)
        self.assertEqual(stats["total_fills"], 7)
        self.assertEqual(stats["tracked_fills"], 6)
        self.assertEqual(stats["unsigned_fills"], 1)
        self.assertEqual(stats["untracked_coin_fills"], 1)

    def test_missing_day_is_zero_not_nan(self):
        fills = {"w1": {"fills": [
            _fill("BTC", 100, 1, _ms("2026-03-15T10:00:00"),
                  dir_="Open Long")]}}
        flows, _, _ = flow.daily_flows(
            fills, start_ms=_ms("2026-03-15T00:00:00"),
            end_ms=_ms("2026-03-18T00:00:00"))
        self.assertTrue((flows.loc["2026-03-16"] == 0.0).all())
        self.assertFalse(flows.isna().any().any())


class TestFlowZ(unittest.TestCase):
    def test_hand_computed_z(self):
        # Trailing 3 days, values [10, 20, 30, 40, 50]. z at index 4
        # uses the last completed day's flow F[3] = 40 against the
        # 3 days BEFORE it, F[0..2] = [10, 20, 30] (mean 20, sample
        # std 10): z = (40 - 20) / 10 = 2.0. Earlier rows are NaN:
        # no full 3-day window exists before the value day.
        idx = pd.date_range("2026-03-15", periods=5, freq="D", tz="UTC")
        flows = pd.DataFrame({"BTC": [10.0, 20.0, 30.0, 40.0, 50.0]},
                             index=idx)
        z = flow.flow_z(flows, trailing_days=3)
        for i in range(4):
            self.assertTrue(math.isnan(z["BTC"].iloc[i]), f"row {i}")
        self.assertAlmostEqual(z["BTC"].iloc[4], 2.0)

    def test_nan_until_full_window_and_flat_history(self):
        idx = pd.date_range("2026-03-15", periods=35, freq="D", tz="UTC")
        flows = pd.DataFrame({"BTC": [5.0] * 35}, index=idx)
        z = flow.flow_z(flows, trailing_days=30)
        # First 31 rows NaN (need 30 trailing days + the shifted day);
        # afterwards NaN too: trailing std is 0 on a flat history.
        self.assertTrue(z["BTC"].isna().all())

    def test_no_lookahead(self):
        # z(D) must not change when later flows change.
        idx = pd.date_range("2026-03-15", periods=40, freq="D", tz="UTC")
        base = [float(i) for i in range(40)]
        z1 = flow.flow_z(pd.DataFrame({"BTC": base}, index=idx),
                         trailing_days=30)
        later = base[:35] + [9999.0] * 5
        z2 = flow.flow_z(pd.DataFrame({"BTC": later}, index=idx),
                         trailing_days=30)
        pd.testing.assert_series_equal(z1["BTC"].iloc[:35],
                                       z2["BTC"].iloc[:35])


class TestGate(unittest.TestCase):
    def _frame(self):
        # One bar per day: long on day 1 (z +1), short on day 2 (z -1),
        # long on day 3 (z NaN), short on day 4 (z 0), long on day 5
        # (z -1), short on day 6 (z +1).
        t = [_ms(f"2026-04-{d:02d}T12:00:00") for d in range(1, 7)]
        return pd.DataFrame({
            "t": t,
            "long_entry": [True, False, True, False, True, False],
            "short_entry": [False, True, False, True, False, True],
            "long_exit": [False, True, False, False, False, False],
            "short_exit": [True, False, False, False, False, False],
        })

    def _z(self):
        idx = pd.date_range("2026-04-01", periods=6, freq="D", tz="UTC")
        return pd.DataFrame(
            {"BTC": [1.0, -1.0, np.nan, 0.0, -1.0, 1.0]}, index=idx)

    def test_veto_logic(self):
        gated, stats = gate.apply_flow_gate(self._frame(), self._z(), "BTC")
        self.assertEqual(list(gated["long_entry"]),
                         [True, False, False, False, False, False])
        self.assertEqual(list(gated["short_entry"]),
                         [False, True, False, False, False, False])
        self.assertEqual(stats["long_signals"], 3)
        self.assertEqual(stats["short_signals"], 3)
        self.assertEqual(stats["long_vetoed"], 2)   # NaN day + wrong sign
        self.assertEqual(stats["short_vetoed"], 2)  # zero-z day + wrong sign
        self.assertEqual(stats["long_kept"], 1)
        self.assertEqual(stats["short_kept"], 1)

    def test_exits_never_gated(self):
        gated, _ = gate.apply_flow_gate(self._frame(), self._z(), "BTC")
        self.assertEqual(list(gated["long_exit"]),
                         [False, True, False, False, False, False])
        self.assertEqual(list(gated["short_exit"]),
                         [True, False, False, False, False, False])

    def test_input_frame_not_modified(self):
        df = self._frame()
        before = df["long_entry"].tolist()
        gate.apply_flow_gate(df, self._z(), "BTC")
        self.assertEqual(df["long_entry"].tolist(), before)
        self.assertNotIn("flow_z", df.columns)

    def test_unknown_coin_raises(self):
        with self.assertRaises(ValueError):
            gate.apply_flow_gate(self._frame(), self._z(), "DOGE")


class TestFetchPaging(unittest.TestCase):
    def test_subdivision_and_dedup(self):
        # Stub api_post: a 10-day range returns exactly the 2,000 cap
        # (forcing subdivision); each half returns 3 distinct fills.
        calls = []

        def stub(payload):
            calls.append((payload["startTime"], payload["endTime"]))
            lo, hi = payload["startTime"], payload["endTime"]
            if hi - lo == 10 * 24 * 3600 * 1000:
                return [{"tid": i, "coin": "BTC", "px": "1", "sz": "1",
                         "time": lo + i} for i in range(2000)]
            mid = (lo + hi) // 2
            return [{"tid": f"{lo}-a", "coin": "BTC", "px": "1", "sz": "1",
                     "time": lo},
                    {"tid": f"{lo}-b", "coin": "BTC", "px": "1", "sz": "1",
                     "time": lo + 1},
                    {"tid": f"{lo}-c", "coin": "BTC", "px": "1", "sz": "1",
                     "time": mid}]

        res = flow.fetch_fills_paged(
            "0x0000000000000000000000000000000000000001",
            _ms("2026-03-15T00:00:00"), _ms("2026-03-25T00:00:00"),
            post=stub)
        # 1 capped chunk -> 2 halves x 3 fills = 6 fills, no dupes.
        self.assertEqual(len(res["fills"]), 6)
        self.assertEqual(len({f["tid"] for f in res["fills"]}), 6)
        self.assertEqual(res["meta"]["subdivisions"], 1)
        self.assertEqual(res["meta"]["chunks"], 3)
        self.assertEqual(res["meta"]["errors"], [])
        self.assertFalse(res["meta"]["timed_out"])
        times = [int(f["time"]) for f in res["fills"]]
        self.assertEqual(times, sorted(times))

    def test_timebox_stops_new_wallets(self):
        def stub(payload):
            return []

        wallets = [("w1", "0x" + "11" * 20), ("w2", "0x" + "22" * 20)]
        out = flow.fetch_all_wallets(
            wallets, start_ms=_ms("2026-03-15T00:00:00"),
            end_ms=_ms("2026-03-16T00:00:00"), timebox_s=0.0, post=stub)
        self.assertEqual(out["w1"]["error"], "not_attempted (timebox)")
        self.assertEqual(out["w2"]["error"], "not_attempted (timebox)")


class TestCostModels(unittest.TestCase):
    def test_maker_haircut_is_9bp_round_trip(self):
        # Maker fee 1.5bp/side + 3.0bp/side adverse-selection haircut
        # = 4.5bp/side = 9bp round trip (vs taker 11bp).
        from strategies.wallet_flow_gate.run_backtest import (
            MAKER_FEE_RATE, MAKER_SLIPPAGE_RATE, TAKER_FEE_RATE,
            TAKER_SLIPPAGE_RATE)
        self.assertAlmostEqual(
            2 * (MAKER_FEE_RATE + MAKER_SLIPPAGE_RATE), 0.0009)
        self.assertAlmostEqual(
            2 * (TAKER_FEE_RATE + TAKER_SLIPPAGE_RATE), 0.0011)


if __name__ == "__main__":
    unittest.main()
