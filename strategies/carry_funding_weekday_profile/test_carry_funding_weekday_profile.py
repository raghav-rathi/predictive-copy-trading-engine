"""Synthetic tests for carry_funding_weekday_profile. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_weekday_profile.weekday_profile import (
    kruskal_wallis, weekday_apr, weekday_of)

H = 3_600_000
DAY = 86_400_000
# 2026-03-16 is a Monday; day index = ms // DAY
MON_MS = 1773619200000


class TestWeekdayOf(unittest.TestCase):
    def test_epoch_thursday(self):
        self.assertEqual(int(weekday_of(np.array([0]))[0]), 3)

    def test_known_monday_and_sunday(self):
        self.assertEqual(int(weekday_of(np.array([MON_MS]))[0]), 0)
        sun = MON_MS + 6 * DAY
        self.assertEqual(int(weekday_of(np.array([sun]))[0]), 6)

    def test_hour_within_day_same_weekday(self):
        t = MON_MS + np.arange(24) * H
        self.assertTrue((weekday_of(t) == 0).all())


def _week(rate_by_weekday, weeks=4):
    t, r = [], []
    for wk in range(weeks):
        for wd in range(7):
            for h in range(24):
                t.append(MON_MS + (wk * 7 + wd) * DAY + h * H)
                r.append([rate_by_weekday[wd]] * 3)
    return np.array(t), np.array(r)


class TestWeekdayApr(unittest.TestCase):
    def test_flat_profile_zero_spread(self):
        t, r = _week([1e-5] * 7)
        profile, hours, spreads = weekday_apr(t, r)
        self.assertAlmostEqual(spreads["basket"], 0.0)
        # 1e-5 x 8760 x 100 = 8.76% APR
        self.assertAlmostEqual(profile["Mon"]["basket"], 8.76)
        self.assertEqual(hours["Sun"], 96)

    def test_spread_detected(self):
        rates = [1e-5] * 7
        rates[6] = -1e-5  # Sunday negative
        t, r = _week(rates)
        profile, _, spreads = weekday_apr(t, r)
        self.assertAlmostEqual(profile["Sun"]["basket"], -8.76)
        self.assertAlmostEqual(spreads["basket"], 17.52)

    def test_per_coin_spreads(self):
        t, r = _week([1e-5] * 7)
        r[:, 2] = np.where(weekday_of(t) == 0, 3e-5, 1e-5)
        _, _, spreads = weekday_apr(t, r)
        self.assertAlmostEqual(spreads["BTC"], 0.0)
        self.assertAlmostEqual(spreads["HYPE"], 17.52)


class TestKruskalWallis(unittest.TestCase):
    def test_identical_groups_h_near_zero(self):
        g = [np.arange(50.0)] * 7
        kw = kruskal_wallis(g)
        self.assertAlmostEqual(kw["h"], 0.0, places=6)
        self.assertEqual(kw["df"], 6)

    def test_separated_groups_large_h(self):
        rng = np.random.default_rng(1)
        groups = [rng.normal(w * 10.0, 1.0, 100) for w in range(7)]
        kw = kruskal_wallis(groups)
        self.assertGreater(kw["h"], 100.0)
        if kw["p_value"] is not None:
            self.assertLess(kw["p_value"], 1e-10)

    def test_same_distribution_small_h(self):
        rng = np.random.default_rng(5)
        groups = [rng.normal(0, 1.0, 500) for _ in range(7)]
        kw = kruskal_wallis(groups)
        self.assertLess(kw["h"], 25.0)

    def test_degenerate(self):
        kw = kruskal_wallis([np.array([1.0])])
        self.assertIsNone(kw["h"])


if __name__ == "__main__":
    unittest.main()
