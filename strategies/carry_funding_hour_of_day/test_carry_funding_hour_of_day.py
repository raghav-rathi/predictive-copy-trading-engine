"""Synthetic tests for carry_funding_hour_of_day. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_hour_of_day.hour_of_day import (
    analyze_series, hour_slots, kruskal_wallis)

H = 3_600_000
START = 1773619200000  # 2026-03-16T00:00:00Z


def series(days, rate_by_hour):
    t, r = [], []
    for d in range(days):
        for h in range(24):
            t.append(START + (d * 24 + h) * H)
            r.append(rate_by_hour(h))
    return np.array(t), np.array(r)


class TestHourOfDay(unittest.TestCase):
    def test_uniform_income_best4_is_uniform_share(self):
        t, r = series(50, lambda h: 1e-4)
        a = analyze_series("X", t, r)
        self.assertAlmostEqual(a["best4_share_of_net"], 4 / 24)
        self.assertAlmostEqual(a["worst4_share_of_net"], 4 / 24)
        self.assertAlmostEqual(a["apr_pct"], 1e-4 * 8760 * 100)
        # APR contributions sum to total APR when slots balanced.
        contrib = sum(s["apr_contribution_pct"]
                      for s in a["slots"].values())
        self.assertAlmostEqual(contrib, a["apr_pct"])
        self.assertEqual(a["slots"]["13"]["hours"], 50)

    def test_concentrated_hours(self):
        # Only hours 0-3 pay; they must be the best 4, share 100%.
        t, r = series(30, lambda h: 4e-4 if h < 4 else 0.0)
        a = analyze_series("X", t, r)
        self.assertEqual(sorted(a["best_hours"]), [0, 1, 2, 3])
        self.assertAlmostEqual(a["best4_share_of_net"], 1.0)
        self.assertAlmostEqual(a["worst4_share_of_net"], 0.0)
        self.assertLess(a["kruskal_wallis"]["p"], 1e-6)

    def test_negative_worst_hours_share(self):
        # Hours 0-3 bleed -1e-4, rest earn +1e-4.
        t, r = series(10, lambda h: -1e-4 if h < 4 else 1e-4)
        a = analyze_series("X", t, r)
        self.assertEqual(sorted(a["worst_hours"]), [0, 1, 2, 3])
        # Net per day = 20e-4 - 4e-4 = 16e-4; worst4 = -4e-4/day.
        self.assertAlmostEqual(a["worst4_share_of_net"], -0.25)
        self.assertAlmostEqual(a["slots"]["0"]["positive_hour_share"], 0.0)
        self.assertAlmostEqual(a["slots"]["5"]["positive_hour_share"], 1.0)

    def test_hour_slots_utc(self):
        self.assertEqual(
            hour_slots([START, START + 13 * H, START + 25 * H]).tolist(),
            [0, 13, 1])

    def test_kruskal_wallis_identical_vs_separated(self):
        rng = np.random.default_rng(3)
        same = [rng.normal(0, 1, 200) for _ in range(24)]
        kw = kruskal_wallis(same)
        self.assertEqual(kw["df"], 23)
        self.assertGreater(kw["p"], 0.01)
        separated = [rng.normal(h, 0.1, 50) for h in range(24)]
        kw2 = kruskal_wallis(separated)
        self.assertGreater(kw2["H"], 500)
        self.assertLess(kw2["p"], 1e-30)

    def test_kruskal_wallis_ties_and_degenerate(self):
        # All values tied: H = 0, p = 1.
        kw = kruskal_wallis([np.ones(10), np.ones(10), np.ones(10)])
        self.assertAlmostEqual(kw["H"], 0.0)
        self.assertAlmostEqual(kw["p"], 1.0)
        self.assertEqual(kruskal_wallis([np.array([1.0])])["p"], 1.0)

    def test_dollars(self):
        t, r = series(1, lambda h: 1e-4)
        a = analyze_series("X", t, r)  # $10k notional default
        self.assertAlmostEqual(a["net_income_usd"], 24.0)


if __name__ == "__main__":
    unittest.main()
