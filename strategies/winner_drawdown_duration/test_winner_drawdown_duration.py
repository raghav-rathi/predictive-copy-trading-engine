"""Synthetic tests for winner_drawdown_duration. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_drawdown_duration.drawdown import analyze, daily_series
from strategies.winner_drawdown_duration import risk as R

DAY = 86_400_000
START = R.START_MS  # 2026-03-14 22:00 UTC; first day = 2026-03-14


def frame(day_pnls):
    """Trades exiting at noon UTC, `day` days after 2026-03-14."""
    noon = START - 10 * 3_600_000  # 2026-03-14 12:00 UTC
    return pd.DataFrame([{"exit_t": noon + d * DAY, "net_pnl": p,
                          "gross_pnl": p, "fees_usd": 0.0}
                         for d, p in day_pnls])


class TestDrawdown(unittest.TestCase):
    def test_rising_book_passes(self):
        a = analyze(frame([(d, 100.0) for d in range(30)]))
        self.assertTrue(a["gate"]["passes"])
        self.assertEqual(a["longest_underwater_days"], 0)
        self.assertEqual(a["pct_days_underwater"], 0.0)
        self.assertAlmostEqual(a["ulcer_index_pct"], 0.0)

    def test_long_underwater_fails(self):
        # Lose on day 0, stay below the $60k peak for 100 days, recover.
        a = analyze(frame([(0, -1000.0), (100, 2000.0)]))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["longest_underwater_days"], 100)
        self.assertIsNone(a["max_dd_peak_day"])  # peak = starting capital
        self.assertEqual(a["days_trough_to_recovery"], 100)

    def test_recovery_and_depth(self):
        a = analyze(frame([(0, 1000.0), (1, -500.0), (2, -500.0),
                           (5, 1500.0)]))
        self.assertAlmostEqual(a["max_drawdown_usd"], -1000.0)
        self.assertEqual(a["max_dd_peak_day"], "2026-03-14")
        self.assertEqual(a["max_dd_trough_day"], "2026-03-16")
        self.assertEqual(a["max_dd_recovery_day"], "2026-03-19")
        self.assertEqual(a["days_peak_to_recovery"], 5)
        self.assertEqual(a["days_trough_to_recovery"], 3)
        self.assertEqual(a["longest_underwater_days"], 4)  # days 1-4
        self.assertEqual(a["longest_losing_day_streak"], 2)

    def test_zero_fill_full_window(self):
        s = daily_series(frame([(0, 50.0)]))
        self.assertEqual(s.index[0].strftime("%Y-%m-%d"), "2026-03-14")
        self.assertEqual(s.index[-1].strftime("%Y-%m-%d"), "2026-12-19")
        self.assertEqual(len(s), 281)
        self.assertAlmostEqual(s.sum(), 50.0)

    def test_empty_fails_closed(self):
        a = analyze(frame([]))
        self.assertEqual(a["trades"], 0)
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertEqual(a["zero_days"], a["days"])

    def test_unrecovered_and_ulcer(self):
        a = analyze(frame([(0, -6000.0)]))  # -10% day 0, never recovers
        self.assertFalse(a["max_dd_recovered"])
        self.assertIsNone(a["max_dd_recovery_day"])
        self.assertGreater(a["ulcer_index_pct"], 9.0)
        self.assertTrue(a["currently_underwater"])
        self.assertGreater(a["pct_days_underwater"], 99.0)


if __name__ == "__main__":
    unittest.main()
