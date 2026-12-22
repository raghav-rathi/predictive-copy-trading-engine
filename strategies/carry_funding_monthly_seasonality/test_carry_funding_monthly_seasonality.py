"""Synthetic tests for carry_funding_monthly_seasonality. No cache/network."""

import calendar
import unittest
from datetime import datetime, timezone

import numpy as np

from strategies.carry_funding_monthly_seasonality.monthly_seasonality import (
    analyze_series, month_keys)

H = 3_600_000


def ts(year, month, day=1, hour=0):
    return int(datetime(year, month, day, hour,
                        tzinfo=timezone.utc).timestamp() * 1000)


def full_month(year, month, rate):
    hours = calendar.monthrange(year, month)[1] * 24
    t = [ts(year, month) + i * H for i in range(hours)]
    return t, [rate] * hours


def join(*parts):
    t, r = [], []
    for pt, pr in parts:
        t += pt
        r += pr
    return np.array(t), np.array(r, dtype=float)


class TestMonthlySeasonality(unittest.TestCase):
    def test_uniform_months_zero_spread(self):
        t, r = join(full_month(2026, 4, 1e-4), full_month(2026, 5, 1e-4))
        a = analyze_series("X", t, r)
        self.assertAlmostEqual(a["full_month_apr_spread_pp"], 0.0)
        self.assertAlmostEqual(a["months"]["2026-04"]["apr_pct"], 87.6)
        self.assertFalse(a["months"]["2026-04"]["partial"])
        self.assertFalse(a["months"]["2026-05"]["partial"])
        # $1/hour at $10k: Apr 720h, May 744h.
        self.assertAlmostEqual(a["net_income_usd"], 1464.0)
        self.assertAlmostEqual(a["months"]["2026-04"]["share_of_net"],
                               720 / 1464)

    def test_seasonal_spread_and_shares(self):
        t, r = join(full_month(2026, 4, 1e-4), full_month(2026, 5, 2e-4))
        a = analyze_series("X", t, r)
        self.assertAlmostEqual(a["full_month_apr_spread_pp"], 87.6)
        self.assertEqual(a["best_full_month"], "2026-05")
        self.assertEqual(a["worst_full_month"], "2026-04")
        self.assertAlmostEqual(
            a["months"]["2026-05"]["share_of_total_income"],
            1488 / (720 + 1488))

    def test_partial_edge_months_flagged_and_excluded_from_gate(self):
        mar = ([ts(2026, 3, 22) + i * H for i in range(240)], [1e-3] * 240)
        dec = ([ts(2026, 12, 1) + i * H for i in range(120)], [-1e-3] * 120)
        t, r = join(mar, full_month(2026, 4, 1e-4),
                    full_month(2026, 5, 1.05e-4), dec)
        a = analyze_series("X", t, r)
        self.assertEqual(a["partial_months"], ["2026-03", "2026-12"])
        self.assertEqual(a["full_months"], ["2026-04", "2026-05"])
        # Spread over Apr-May only, despite extreme partial months.
        self.assertAlmostEqual(a["full_month_apr_spread_pp"], 4.38)

    def test_month_keys_year_boundary(self):
        self.assertEqual(
            month_keys([ts(2026, 12, 31, 23), ts(2027, 1, 1, 0)]),
            [(2026, 12), (2027, 1)])

    def test_negative_month_share(self):
        t, r = join(full_month(2026, 4, -1e-4), full_month(2026, 5, 2e-4))
        a = analyze_series("X", t, r)
        self.assertAlmostEqual(a["months"]["2026-04"]["share_of_net"],
                               -720 / 768)
        self.assertAlmostEqual(
            a["months"]["2026-04"]["positive_hour_share"], 0.0)

    def test_expected_hours_leap_february(self):
        t = np.array([ts(2028, 2) + i * H for i in range(24)])
        a = analyze_series("X", t, np.full(24, 1e-4))
        feb = a["months"]["2028-02"]
        self.assertEqual(feb["expected_hours"], 29 * 24)
        self.assertTrue(feb["partial"])

    def test_positive_hour_share_mixed(self):
        t = np.array([ts(2026, 4) + i * H for i in range(4)])
        a = analyze_series("X", t, np.array([1e-4, 2e-4, -1e-4, 0.0]))
        self.assertAlmostEqual(
            a["months"]["2026-04"]["positive_hour_share"], 0.5)
        self.assertAlmostEqual(a["net_income_usd"], 2.0)

    def test_shares_sum_to_one(self):
        t, r = join(full_month(2026, 4, 1e-4), full_month(2026, 5, 3e-4),
                    full_month(2026, 6, -0.5e-4))
        a = analyze_series("X", t, r)
        self.assertAlmostEqual(
            sum(m["share_of_net"] for m in a["months"].values()), 1.0)

    def test_basket_notional_dollars(self):
        t = np.array([ts(2026, 4) + i * H for i in range(24)])
        a = analyze_series("BASKET", t, np.full(24, 1e-4),
                           notional_usd=30_000.0)
        self.assertAlmostEqual(a["net_income_usd"], 72.0)
        self.assertAlmostEqual(a["apr_pct"], 87.6)

    def test_empty_series(self):
        a = analyze_series("X", np.array([], dtype=np.int64),
                           np.array([], dtype=float))
        self.assertEqual(a["months"], {})
        self.assertIsNone(a["full_month_apr_spread_pp"])
        self.assertEqual(a["apr_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
