"""Unit tests for flow_gate_v2 — synthetic data only.

No network, no live fills, no disk reads of real data: every test
builds its own fills / frames in memory. Must pass with HOME pointed
at an empty directory.
"""

import math
import unittest
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from strategies.flow_gate_v2 import flow_weekly as fw
from strategies.flow_gate_v2 import gate_weekly as gw


def _ms(iso: str) -> int:
    return int(datetime.fromisoformat(iso).replace(
        tzinfo=timezone.utc).timestamp() * 1000)


def _fill(coin, px, sz, time_ms, dir_="Open Long", tid=None):
    f = {"coin": coin, "px": str(px), "sz": str(sz),
         "time": str(time_ms), "dir": dir_}
    if tid is not None:
        f["tid"] = tid
    return f


def _daily_frame(values, start="2026-03-14", coins=("BTC",)):
    days = pd.date_range(pd.Timestamp(start, tz="UTC"),
                         periods=len(values), freq="D", tz="UTC")
    data = {}
    for c in coins:
        data[c] = [float(v) for v in values]
    return pd.DataFrame(data, index=days)


class TestWeeklyAggregation(unittest.TestCase):
    def test_rolling_7day_sum(self):
        # 10 days of 1.0: W is NaN for the first 6 days, then 7.0.
        daily = _daily_frame([1.0] * 10)
        w = fw.weekly_flows(daily)
        self.assertTrue(w["BTC"].iloc[:6].isna().all())
        self.assertTrue((w["BTC"].iloc[6:] == 7.0).all())

    def test_rolling_7day_sum_varying(self):
        daily = _daily_frame([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        w = fw.weekly_flows(daily)
        # W(day 7) = 1+..+7 = 28; W(day 8) = 2+..+8 = 35.
        self.assertEqual(w["BTC"].iloc[6], 28.0)
        self.assertEqual(w["BTC"].iloc[7], 35.0)

    def test_z_nan_until_window_complete(self):
        # 40 days of varying flows: W is valid from index 6, the
        # trailing 30-week mean/std needs 30 prior weekly values,
        # so the first valid z is at index 37 (6 + 1 + 30).
        rng = np.random.default_rng(0)
        daily = _daily_frame(rng.normal(0, 100, 40))
        z = fw.weekly_flow_z(fw.weekly_flows(daily))
        self.assertTrue(z["BTC"].iloc[:37].isna().all())
        self.assertFalse(pd.isna(z["BTC"].iloc[37]))

    def test_z_no_lookahead(self):
        # Changing a LATER day's flow must not change z on or
        # before that day.
        rng = np.random.default_rng(1)
        vals = list(rng.normal(0, 100, 60))
        z0 = fw.weekly_flow_z(fw.weekly_flows(_daily_frame(vals)))
        vals2 = list(vals)
        vals2[40] += 10_000.0  # perturb day 40 only
        z1 = fw.weekly_flow_z(fw.weekly_flows(_daily_frame(vals2)))
        # z(D) for D <= 40 uses flows only through day 39.
        pd.testing.assert_series_equal(z0["BTC"].iloc[:41],
                                       z1["BTC"].iloc[:41])
        # And z after day 40+7 (once the perturbed week enters
        # the trailing window) must differ somewhere.
        self.assertFalse(z0["BTC"].iloc[48:].equals(z1["BTC"].iloc[48:]))

    def test_z_zero_std_is_nan_not_zero(self):
        # Flat weekly flow: std is 0 -> z stays NaN, never 0
        # (a 0 would wrongly veto both sides the same way a
        # missing value does, but must not masquerade as data).
        daily = _daily_frame([5.0] * 60)
        z = fw.weekly_flow_z(fw.weekly_flows(daily))
        self.assertTrue(z["BTC"].isna().all())

    def test_z_sign_matches_value_vs_trailing_mean(self):
        # First 40 days flow 0, then a big positive week: the
        # z for the day after that week must be positive.
        vals = [0.0] * 40 + [1000.0] * 7 + [0.0] * 13
        z = fw.weekly_flow_z(fw.weekly_flows(_daily_frame(vals)))
        # W(46) = 7000 (the big week); z(47) uses W(46) vs the
        # trailing 30 weekly values (all 0 except the rising edge).
        self.assertGreater(z["BTC"].iloc[47], 0.0)


class TestMergeIncrement(unittest.TestCase):
    def test_partial_dec8_replaced_and_dec9_appended(self):
        cached = _daily_frame(
            [100.0, 200.0], start="2026-12-07", coins=("BTC", "ETH", "HYPE"))
        cached_counts = pd.DataFrame(
            1, index=cached.index, columns=list(cached.columns))
        # Fresh fills: Dec 8 full day buys 10 @ 50 (signed +500)
        # and Dec 9 sells 4 @ 25 (signed -100), BTC only.
        fetched = {"w1": {
            "fills": [
                _fill("BTC", 50, 10, _ms("2026-12-08T06:00:00+00:00"),
                      dir_="Open Long", tid="a"),
                _fill("BTC", 25, 4, _ms("2026-12-09T03:00:00+00:00"),
                      dir_="Open Short", tid="b"),
            ],
            "error": None, "address": "0x0",
            "meta": {"chunks": 1, "subdivisions": 0,
                     "truncated_chunks": [], "errors": [],
                     "timed_out": False}}}
        flows, counts, stats = fw.merge_increment(cached, cached_counts,
                                                  fetched)
        # Cached Dec 7 untouched; Dec 8 REPLACED (was 100, now +500);
        # Dec 9 appended (-100). Other coins 0 on the new days.
        self.assertEqual(flows.loc["2026-12-07", "BTC"], 100.0)
        self.assertEqual(flows.loc["2026-12-08", "BTC"], 500.0)
        self.assertEqual(flows.loc["2026-12-09", "BTC"], -100.0)
        self.assertEqual(flows.loc["2026-12-08", "ETH"], 0.0)
        self.assertEqual(counts.loc["2026-12-08", "BTC"], 1)
        self.assertEqual(counts.loc["2026-12-09", "BTC"], 1)
        self.assertTrue(stats["dec8_replaced_partial"])
        # Inputs not modified.
        self.assertEqual(cached.loc["2026-12-08", "BTC"], 200.0)


class TestCurlFallbackGuards(unittest.TestCase):
    def test_non_list_response_is_recorded_not_empty_success(self):
        # Regression: a 429 error object used to parse as "0 fills,
        # success". A non-list response must be recorded as a
        # failed chunk, never silently trusted as empty.
        orig = fw.curl_post
        fw.curl_post = lambda payload, timeout_s=30: {
            "error": "too many requests"}
        try:
            res = fw.fetch_fills_paged_curl(
                "0x0000000000000000000000000000000000000000",
                _ms("2026-12-08T00:00:00+00:00"),
                _ms("2026-12-08T06:00:00+00:00"))
        finally:
            fw.curl_post = orig
        self.assertEqual(res["fills"], [])
        self.assertEqual(res["meta"]["chunks"], 1)
        self.assertTrue(res["meta"]["errors"])
        self.assertIn("non-list response", res["meta"]["errors"][0])

    def test_list_response_passes_through(self):
        orig = fw.curl_post
        fw.curl_post = lambda payload, timeout_s=30: [
            _fill("BTC", 50, 2, _ms("2026-12-08T01:00:00+00:00"),
                  dir_="Open Long", tid="x1")]
        try:
            res = fw.fetch_fills_paged_curl(
                "0x0000000000000000000000000000000000000000",
                _ms("2026-12-08T00:00:00+00:00"),
                _ms("2026-12-08T06:00:00+00:00"))
        finally:
            fw.curl_post = orig
        self.assertEqual(len(res["fills"]), 1)
        self.assertEqual(res["meta"]["errors"], [])


class TestWeeklyGate(unittest.TestCase):
    def _bars(self):
        # 3 days x 3 bars: day 1 long+short, day 2 long+short,
        # day 3 long+short.
        rows = []
        for day, (le, se) in enumerate([(True, True), (True, True),
                                        (True, True)]):
            base = _ms(f"2026-12-0{day + 1}T00:00:00+00:00")
            for h in range(3):
                rows.append({"t": base + h * 3_600_000,
                             "long_entry": le if h == 0 else False,
                             "short_entry": se if h == 1 else False})
        return pd.DataFrame(rows)

    def test_gate_uses_weekly_z_sign(self):
        z = pd.DataFrame(
            {"BTC": [1.5, -2.0, np.nan]},
            index=pd.DatetimeIndex(["2026-12-01", "2026-12-02", "2026-12-03"],
                                   tz="UTC"))
        gated, stats = gw.apply_weekly_flow_gate(self._bars(), z, "BTC")
        # Day 1 (z>0): long kept, short vetoed.
        # Day 2 (z<0): long vetoed, short kept.
        # Day 3 (z NaN): both vetoed.
        self.assertEqual(stats["long_kept"], 1)
        self.assertEqual(stats["short_kept"], 1)
        self.assertEqual(stats["long_vetoed"], 2)
        self.assertEqual(stats["short_vetoed"], 2)
        self.assertEqual(stats["gate"], "weekly_flow_z")
        self.assertTrue(gated.loc[0, "long_entry"])
        self.assertFalse(gated.loc[0, "short_entry"])
        self.assertFalse(gated.loc[3, "long_entry"])
        self.assertTrue(gated.loc[4, "short_entry"])
        self.assertFalse(gated.loc[6, "long_entry"])
        self.assertFalse(gated.loc[7, "short_entry"])

    def test_gate_rejects_unknown_coin(self):
        z = pd.DataFrame(
            {"BTC": [1.0]},
            index=pd.DatetimeIndex(["2026-12-01"], tz="UTC"))
        with self.assertRaises(ValueError):
            gw.apply_weekly_flow_gate(self._bars(), z, "ETH")


if __name__ == "__main__":
    unittest.main()
