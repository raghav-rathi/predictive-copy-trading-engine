"""Synthetic tests for dow_hammer_daily_correlation. No cache/network."""

import unittest

import pandas as pd

from strategies.dow_hammer_daily_correlation.daily_correlation import (
    analyze, daily_series, pearson, spearman)

DAY = 86_400_000
T0 = 1773525600000


def frame(rows):
    return pd.DataFrame(rows, columns=["underlying", "exit_t", "net_pnl",
                                       "gross_pnl", "fees_usd"])


def rows_for(underlying, pnls, start_day=0):
    return [(underlying, T0 + (start_day + i) * DAY, p, p + 1.0, 1.0)
            for i, p in enumerate(pnls)]


class TestDailyCorrelation(unittest.TestCase):
    def test_pearson_perfect_and_undefined(self):
        self.assertAlmostEqual(pearson([1, 2, 3], [2, 4, 6]), 1.0)
        self.assertIsNone(pearson([1, 1, 1], [2, 4, 6]))
        self.assertIsNone(pearson([1, 2], [2, 4]))

    def test_spearman_monotone(self):
        self.assertAlmostEqual(spearman([1, 2, 3, 4], [1, 8, 27, 64]), 1.0)

    def test_daily_series_sums_same_day(self):
        tr = frame(rows_for("hammer", [10.0]) +
                   [("hammer", T0 + 3_600_000, 5.0, 6.0, 1.0)])
        s = daily_series(tr, "hammer")
        self.assertEqual(len(s), 1)
        self.assertAlmostEqual(list(s.values())[0], 15.0)

    def test_uncorrelated_broad_overlap_passes(self):
        dow = [10.0, -10.0] * 25
        ham = [10.0, 10.0, -10.0, -10.0] * 12 + [10.0, 10.0]
        a = analyze(frame(rows_for("day_of_week_effect", dow) +
                          rows_for("hammer", ham)))
        self.assertEqual(a["both_active_days"], 50)
        self.assertLessEqual(abs(a["pearson_rho_daily"]), 0.30)
        self.assertTrue(a["gate"]["passes"])

    def test_perfectly_correlated_fails(self):
        pnls = [float(i % 7 - 3) * 10 or 5.0 for i in range(50)]
        a = analyze(frame(rows_for("day_of_week_effect", pnls) +
                          rows_for("hammer", pnls)))
        self.assertAlmostEqual(a["pearson_rho_daily"], 1.0)
        self.assertFalse(a["gate"]["passes"])
        self.assertAlmostEqual(a["diversification_ratio"], 1.0, places=6)

    def test_thin_overlap_fails(self):
        a = analyze(frame(rows_for("day_of_week_effect", [10.0] * 5) +
                          rows_for("hammer", [-3.0] * 5, start_day=100)))
        self.assertEqual(a["both_active_days"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_empty(self):
        a = analyze(frame([]))
        self.assertEqual(a["calendar_days"], 0)
        self.assertFalse(a["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
