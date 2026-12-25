"""Synthetic tests for winner_thursday_dependence. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_thursday_dependence.thursday_dependence import (
    analyze, entry_weekdays, per_weekday, slice_stats)

DAY = 86_400_000
MON = 1773662400000  # 2026-03-16 12:00 UTC, a Monday
THU = MON + 3 * DAY  # 2026-03-19, a Thursday


def frame(rows):
    """rows: list of (weekday_offset_from_mon, net_pnl, underlying)."""
    return pd.DataFrame({
        "net_pnl": [r[1] for r in rows],
        "gross_pnl": [r[1] for r in rows],
        "fees_usd": [0.0] * len(rows),
        "entry_t": [MON + r[0] * DAY for r in rows],
        "exit_t": [MON + r[0] * DAY + 3_600_000 for r in rows],
        "coin": ["BTC"] * len(rows),
        "underlying": [r[2] for r in rows]})


class TestPrimitives(unittest.TestCase):
    def test_entry_weekdays_known(self):
        df = frame([(d, 1.0, "hammer") for d in range(7)])
        self.assertEqual(entry_weekdays(df).tolist(), list(range(7)))

    def test_thursday_anchor(self):
        df = frame([(3, 1.0, "hammer")])
        self.assertEqual(int(df["entry_t"][0]), THU)
        self.assertEqual(entry_weekdays(df).tolist(), [3])

    def test_slice_stats_pf(self):
        s = slice_stats(np.array([100.0, -50.0, 30.0, -20.0]))
        self.assertEqual(s["trades"], 4)
        self.assertAlmostEqual(s["net_pnl_usd"], 60.0)
        self.assertAlmostEqual(s["profit_factor"], 130.0 / 70.0)
        self.assertAlmostEqual(s["win_rate"], 0.5)

    def test_per_weekday_zero_filled(self):
        pw = per_weekday(np.array([10.0, -4.0]), np.array([3, 3]))
        self.assertEqual(set(pw), {"Mon", "Tue", "Wed", "Thu",
                                   "Fri", "Sat", "Sun"})
        self.assertEqual(pw["Thu"]["trades"], 2)
        self.assertAlmostEqual(pw["Thu"]["net_pnl_usd"], 6.0)
        self.assertEqual(pw["Mon"]["trades"], 0)
        self.assertIsNone(pw["Mon"]["profit_factor"])


class TestAnalyze(unittest.TestCase):
    def test_share_and_leave_out_arithmetic(self):
        rows = ([(3, 75.0, "day_of_week_effect")] * 4
                + [(0, 25.0, "day_of_week_effect")] * 4
                + [(1, -10.0, "hammer")] * 4)
        a = analyze(frame(rows))
        # dow net 400, Thursday dow net 300 -> 75% share.
        self.assertAlmostEqual(a["thursday_share_of_dow_net"], 0.75)
        ex = a["leave_thursday_out_pooled"]
        self.assertEqual(ex["trades"], 8)
        self.assertAlmostEqual(ex["net_pnl_usd"], 60.0)
        self.assertAlmostEqual(ex["profit_factor"], 100.0 / 40.0)
        self.assertAlmostEqual(
            a["per_weekday_dow"]["Thu"]["expectancy_usd"], 75.0)
        self.assertAlmostEqual(
            a["per_weekday_pooled"]["Tue"]["net_pnl_usd"], -40.0)

    def test_spread_book_passes(self):
        rows = []
        for d in range(7):  # dow profit spread over every weekday
            rows += [(d, 40.0, "day_of_week_effect")] * 3
            rows += [(d, -10.0, "day_of_week_effect")]
        rows += [(0, 20.0, "hammer")] * 10
        a = analyze(frame(rows))
        self.assertLessEqual(a["thursday_share_of_dow_net"], 0.60)
        self.assertGreater(
            a["leave_thursday_out_pooled"]["net_pnl_usd"], 0)
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_thursday_concentrated_fails(self):
        rows = ([(3, 100.0, "day_of_week_effect")] * 20
                + [(0, 5.0, "day_of_week_effect")] * 10
                + [(1, 5.0, "hammer")] * 10)
        a = analyze(frame(rows))
        self.assertGreater(a["thursday_share_of_dow_net"], 0.60)
        self.assertFalse(a["gate"]["passes"])

    def test_ex_thursday_negative_fails_despite_share(self):
        rows = ([(3, 50.0, "day_of_week_effect")] * 10
                + [(0, 50.0, "day_of_week_effect")] * 10
                + [(1, -200.0, "hammer")] * 10)
        a = analyze(frame(rows))
        self.assertAlmostEqual(a["thursday_share_of_dow_net"], 0.5)
        self.assertLess(a["leave_thursday_out_pooled"]["net_pnl_usd"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([(0, 100.0, "day_of_week_effect")] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_dow_net_nonpositive_share_none(self):
        rows = ([(3, -50.0, "day_of_week_effect")] * 20
                + [(0, 100.0, "hammer")] * 20)
        a = analyze(frame(rows))
        self.assertIsNone(a["thursday_share_of_dow_net"])
        self.assertFalse(a["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
