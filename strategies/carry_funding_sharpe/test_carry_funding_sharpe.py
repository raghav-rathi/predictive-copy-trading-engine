"""Synthetic tests for carry_funding_sharpe. No cache/network."""

import math
import unittest

import numpy as np

from strategies.carry_funding_sharpe.funding_sharpe import (
    analyze_series, daily_income)

H = 3_600_000
START = 1775001600000  # 2026-04-01T00:00:00Z


def days_series(daily_rates):
    """Full UTC days from 2026-04-01, constant hourly rate per day.

    Rate 1e-4 at $10k = $1/hour = $24/day.
    """
    t, r = [], []
    for d, rate in enumerate(daily_rates):
        for h in range(24):
            t.append(START + (d * 24 + h) * H)
            r.append(rate)
    return np.array(t), np.array(r, dtype=float)


class TestFundingSharpe(unittest.TestCase):
    def test_uniform_daily_income(self):
        t, r = days_series([1e-4] * 10)
        a = analyze_series("X", t, r)
        self.assertEqual(a["complete_days"], 10)
        self.assertAlmostEqual(a["daily_mean_usd"], 24.0)
        self.assertAlmostEqual(a["daily_std_usd"], 0.0)
        self.assertIsNone(a["sharpe_annualized"])  # zero dispersion
        self.assertIsNone(a["sortino_annualized"])  # no negative day
        self.assertAlmostEqual(a["positive_day_share"], 1.0)

    def test_alternating_days_sharpe(self):
        # Daily $24 / $72: mean 48, sample std sqrt(1152).
        t, r = days_series([1e-4, 3e-4])
        a = analyze_series("X", t, r)
        self.assertAlmostEqual(a["daily_mean_usd"], 48.0)
        self.assertAlmostEqual(a["daily_std_usd"], math.sqrt(1152.0))
        self.assertAlmostEqual(a["sharpe_annualized"],
                               math.sqrt(2.0) * math.sqrt(365.0))
        self.assertAlmostEqual(a["daily_median_usd"], 48.0)
        self.assertEqual(a["best_day"], "2026-04-02")
        self.assertEqual(a["worst_day"], "2026-04-01")

    def test_negative_days_sortino_zero_mean(self):
        # Daily +24/-24/+24/-24: mean 0, downside sqrt(288).
        t, r = days_series([1e-4, -1e-4, 1e-4, -1e-4])
        a = analyze_series("X", t, r)
        self.assertAlmostEqual(a["daily_mean_usd"], 0.0)
        self.assertAlmostEqual(a["sharpe_annualized"], 0.0)
        self.assertAlmostEqual(a["sortino_annualized"], 0.0)
        self.assertAlmostEqual(a["downside_deviation_usd"],
                               math.sqrt(288.0))
        self.assertAlmostEqual(a["positive_day_share"], 0.5)
        self.assertEqual(a["negative_days"], 2)

    def test_sortino_positive_mean_one_negative_day(self):
        # Daily +48/-24: mean 12, downside sqrt(288), std sqrt(2592).
        t, r = days_series([2e-4, -1e-4])
        a = analyze_series("X", t, r)
        self.assertAlmostEqual(
            a["sortino_annualized"],
            12.0 / math.sqrt(288.0) * math.sqrt(365.0))
        self.assertAlmostEqual(
            a["sharpe_annualized"],
            12.0 / math.sqrt(2592.0) * math.sqrt(365.0))

    def test_partial_day_excluded(self):
        t, r = days_series([1e-4])
        # Append 5 hours of the next day at a huge rate.
        t = np.concatenate([t, START + (24 + np.arange(5)) * H])
        r = np.concatenate([r, np.full(5, 1e-2)])
        a = analyze_series("X", t, r)
        self.assertEqual(a["complete_days"], 1)
        self.assertEqual(a["partial_days_excluded"], ["2026-04-02"])
        self.assertAlmostEqual(a["daily_mean_usd"], 24.0)

    def test_daily_grouping_utc_boundary(self):
        # One hour at 2026-04-01T23:00Z, then a full 2026-04-02.
        t = [START + 23 * H] + [START + (24 + h) * H for h in range(24)]
        dates, income, partial = daily_income(
            np.array(t), np.full(25, 1e-4))
        self.assertEqual(dates, ["2026-04-02"])
        self.assertEqual(partial, ["2026-04-01"])
        self.assertAlmostEqual(income[0], 24.0)

    def test_sharpe_scale_invariant_to_notional(self):
        t, r = days_series([1e-4, 3e-4, 2e-4, -1e-4])
        a = analyze_series("X", t, r, notional_usd=10_000.0)
        b = analyze_series("BASKET", t, r, notional_usd=30_000.0)
        self.assertAlmostEqual(a["sharpe_annualized"],
                               b["sharpe_annualized"])
        self.assertAlmostEqual(b["daily_mean_usd"],
                               3 * a["daily_mean_usd"])

    def test_apr_and_net(self):
        t, r = days_series([1e-4])
        a = analyze_series("X", t, r)
        self.assertAlmostEqual(a["apr_pct"], 87.6)
        self.assertAlmostEqual(a["net_income_usd"], 24.0)

    def test_empty_series(self):
        a = analyze_series("X", np.array([], dtype=np.int64),
                           np.array([], dtype=float))
        self.assertEqual(a["complete_days"], 0)
        self.assertIsNone(a["sharpe_annualized"])
        self.assertEqual(a["positive_day_share"], 0.0)


if __name__ == "__main__":
    unittest.main()
