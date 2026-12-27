"""Synthetic tests for winner_exit_hour_profile. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_exit_hour_profile.exit_hour_profile import (
    analyze, hour_profile)

H = 3_600_000
D = 24 * H
BASE = (1773525600000 // D) * D  # UTC midnight


def frame(pnls, exit_hours, entry_hours=None):
    if entry_hours is None:
        entry_hours = exit_hours
    return pd.DataFrame({
        "net_pnl": pnls, "gross_pnl": pnls,
        "fees_usd": [0.0] * len(pnls),
        "entry_t": [BASE + int(h * H) for h in entry_hours],
        "exit_t": [BASE + int(h * H) for h in exit_hours],
        "coin": ["BTC"] * len(pnls)})


class TestProfile(unittest.TestCase):
    def test_all_24_hours_reported(self):
        p = hour_profile(frame([10.0], [3]), "exit_t")
        self.assertEqual(len(p["per_hour"]), 24)
        self.assertEqual(p["per_hour"]["3"]["trades"], 1)
        self.assertEqual(p["per_hour"]["4"]["trades"], 0)
        self.assertIsNone(p["per_hour"]["4"]["expectancy_usd"])
        self.assertEqual(p["empty_hours"], 23)

    def test_hour_wraps_next_day(self):
        p = hour_profile(frame([10.0, 20.0], [3, 27]), "exit_t")
        self.assertEqual(p["per_hour"]["3"]["trades"], 2)
        self.assertEqual(p["per_hour"]["3"]["net_usd"], 30.0)

    def test_win_rate_and_expectancy(self):
        p = hour_profile(frame([100.0, -50.0, -10.0], [5, 5, 5]),
                         "exit_t")
        self.assertAlmostEqual(p["per_hour"]["5"]["win_rate"], 1 / 3)
        self.assertAlmostEqual(p["per_hour"]["5"]["expectancy_usd"],
                               40.0 / 3)

    def test_max_share_and_positive_hours(self):
        # Hour 0: +300, hour 1: +100 -> pooled 400, max share 75%.
        p = hour_profile(frame([300.0, 100.0], [0, 1]), "exit_t")
        self.assertEqual(p["max_hour"], 0)
        self.assertAlmostEqual(p["max_hour_share_of_pooled_net"], 0.75)
        self.assertEqual(p["positive_hours"], 2)


class TestAnalyze(unittest.TestCase):
    def test_spread_book_passes(self):
        # 48 trades: +10 in every hour twice -> max share 20/480,
        # 24 positive hours.
        pnls = [10.0] * 48
        hours = list(range(24)) * 2
        a = analyze(frame(pnls, hours))
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertEqual(a["exit_hour"]["positive_hours"], 24)

    def test_concentrated_book_fails_share(self):
        pnls = [1000.0] + [1.0] * 39
        hours = [0] + [i % 24 for i in range(39)]
        a = analyze(frame(pnls, hours))
        self.assertFalse(a["gate"]["passes"])
        self.assertGreater(
            a["exit_hour"]["max_hour_share_of_pooled_net"], 0.25)

    def test_few_positive_hours_fails(self):
        # Net spread thin but only 4 hours positive.
        pnls = [25.0] * 40
        hours = [i % 4 for i in range(40)]
        a = analyze(frame(pnls, hours))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["exit_hour"]["positive_hours"], 4)
        self.assertLessEqual(
            a["exit_hour"]["max_hour_share_of_pooled_net"], 0.25)

    def test_entry_sensitivity_present(self):
        a = analyze(frame([10.0] * 48, list(range(24)) * 2,
                          entry_hours=[0] * 48))
        self.assertEqual(
            a["entry_hour_sensitivity"]["max_hour"], 0)
        self.assertAlmostEqual(
            a["entry_hour_sensitivity"]
            ["max_hour_share_of_pooled_net"], 1.0)

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([10.0] * 5, [0, 1, 2, 3, 4]))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")


if __name__ == "__main__":
    unittest.main()
