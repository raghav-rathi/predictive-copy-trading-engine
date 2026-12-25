"""Synthetic tests for winner_rolling_sharpe_stability. No cache/network."""

import math
import unittest

import numpy as np
import pandas as pd

from strategies.winner_rolling_sharpe_stability.rolling_sharpe import (
    analyze, daily_pnl, rolling_sharpe, rolling_stats, sharpe)
from strategies.winner_rolling_sharpe_stability import risk as R

DAY = 86_400_000
START = R.START_MS  # 2026-03-14 22:00 UTC


def frame(day_pnls):
    """One closed trade per (day_offset, net_pnl), exiting midday UTC."""
    rows = [{"net_pnl": pnl, "gross_pnl": pnl, "fees_usd": 0.0,
             "entry_t": START + d * DAY, "exit_t": START + d * DAY + 3_600_000,
             "coin": "BTC", "underlying": "day_of_week_effect"}
            for d, pnl in day_pnls]
    return pd.DataFrame(rows)


class TestDailyPnl(unittest.TestCase):
    def test_zero_filled_across_window_days(self):
        # Default window touches 2026-03-14..2026-12-25 = 287 days.
        daily = daily_pnl(frame([(0, 100.0), (2, -40.0), (2, 10.0)]))
        self.assertEqual(len(daily), 287)
        self.assertAlmostEqual(daily.iloc[0], 100.0)
        self.assertAlmostEqual(daily.iloc[1], 0.0)
        self.assertAlmostEqual(daily.iloc[2], -30.0)
        self.assertAlmostEqual(daily.sum(), 70.0)

    def test_empty_trades_all_zero(self):
        daily = daily_pnl(pd.DataFrame(columns=["net_pnl", "exit_t"]))
        self.assertEqual(len(daily), 287)
        self.assertTrue((daily == 0).all())


class TestSharpe(unittest.TestCase):
    def test_known_value(self):
        x = np.array([100.0, -50.0, 100.0, -50.0])
        expected = (x.mean() / x.std(ddof=1)) * math.sqrt(365)
        self.assertAlmostEqual(sharpe(x), expected)

    def test_base_cancels(self):
        x = np.array([100.0, -50.0, 30.0, 80.0, -20.0])
        self.assertAlmostEqual(sharpe(x, base=30_000.0),
                               sharpe(x, base=10_000.0))

    def test_degenerate(self):
        self.assertEqual(sharpe(np.zeros(90)), 0.0)
        self.assertEqual(sharpe(np.full(90, 10.0)), math.inf)
        self.assertEqual(sharpe(np.array([5.0])), 0.0)


class TestRolling(unittest.TestCase):
    def test_window_count_and_dates(self):
        daily = daily_pnl(frame([(i, 10.0) for i in range(100)]),
                          START, START + 100 * DAY)
        windows = rolling_sharpe(daily, 90)
        # Window days: 2026-03-14 .. +100d touches 101 calendar days.
        self.assertEqual(len(daily), 101)
        self.assertEqual(len(windows), 12)
        self.assertEqual(windows[0]["start_date"], "2026-03-14")

    def test_stats_min_median_frac(self):
        idx = pd.date_range("2026-01-01", periods=100, freq="D", tz="UTC")
        daily = pd.Series([100.0, -50.0] * 50, index=idx)
        s = rolling_stats(daily, 60)
        self.assertEqual(s["windows"], 41)
        self.assertEqual(s["frac_positive"], 1.0)
        self.assertLessEqual(s["min_sharpe"], s["median_sharpe"])
        self.assertLessEqual(s["median_sharpe"], s["max_sharpe"])


class TestAnalyze(unittest.TestCase):
    def test_strong_book_passes(self):
        trades = frame([(i, 90.0 if i % 2 else 110.0) for i in range(200)])
        a = analyze(trades)
        self.assertEqual(a["rolling"]["90"]["frac_positive"], 1.0)
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_weak_book_fails(self):
        trades = frame([(i, -90.0 if i % 2 else -110.0)
                        for i in range(200)])
        a = analyze(trades)
        self.assertLess(a["rolling"]["90"]["frac_positive"], 0.80)
        self.assertFalse(a["gate"]["passes"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([(i, 100.0) for i in range(10)]))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_gate_keys(self):
        a = analyze(frame([(i, 50.0) for i in range(40)]))
        self.assertEqual(a["gate"]["window_days"], 90)
        self.assertEqual(a["gate"]["gate_min_frac_positive"], 0.80)
        self.assertEqual(set(a["rolling"]), {"60", "90"})


if __name__ == "__main__":
    unittest.main()
