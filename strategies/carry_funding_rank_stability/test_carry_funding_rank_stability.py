"""Synthetic tests for carry_funding_rank_stability. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_rank_stability.rank_stability import (
    daily_means, kendall_tau, rank_stats)

H = 3_600_000
START_DAY = 20000


class TestKendallTau(unittest.TestCase):
    def test_identical_ranking(self):
        self.assertAlmostEqual(kendall_tau([3, 2, 1], [30, 20, 10]), 1.0)

    def test_reversed_ranking(self):
        self.assertAlmostEqual(kendall_tau([3, 2, 1], [10, 20, 30]), -1.0)

    def test_one_swap(self):
        self.assertAlmostEqual(kendall_tau([3, 2, 1], [3, 1, 2]), 1 / 3)

    def test_too_short(self):
        self.assertIsNone(kendall_tau([1], [1]))


class TestDailyMeans(unittest.TestCase):
    def test_full_days_kept_partial_dropped(self):
        t, r = [], []
        for d in range(3):
            for h in range(24):
                t.append((START_DAY + d) * 86_400_000 + h * H)
                r.append([1e-5, 2e-5, 3e-5])
        for h in range(5):  # partial day
            t.append((START_DAY + 3) * 86_400_000 + h * H)
            r.append([9e-5, 9e-5, 9e-5])
        days, daily = daily_means(np.array(t), np.array(r))
        self.assertEqual(len(days), 3)
        self.assertAlmostEqual(daily[0, 2], 3e-5)


class TestRankStats(unittest.TestCase):
    def test_stable_ranking_persists(self):
        rng = np.random.default_rng(2)
        base = np.array([1e-5, 2e-5, 4e-5])
        daily = base + rng.normal(0, 1e-6, (120, 3))
        s = rank_stats(daily)
        self.assertGreater(s["top_persistence"], 0.9)
        self.assertGreater(s["mean_tau"], 0.8)
        self.assertAlmostEqual(s["leader_share"]["HYPE"], 1.0)

    def test_random_ranking_near_chance(self):
        rng = np.random.default_rng(4)
        daily = rng.normal(2e-5, 2e-5, (400, 3))
        s = rank_stats(daily)
        self.assertLess(s["top_persistence"], 0.55)
        self.assertLess(abs(s["mean_tau"]), 0.2)

    def test_too_short(self):
        s = rank_stats(np.ones((10, 3)) * 1e-5)
        self.assertIsNone(s["top_persistence"])

    def test_rotating_leader_low_persistence(self):
        daily = np.tile(np.array([1e-5, 2e-5, 3e-5]), (90, 1))
        for d in range(90):  # leader rotates weekly blocks
            daily[d] = np.roll(daily[d], (d // 7) % 3)
        s = rank_stats(daily)
        self.assertLess(s["mean_tau"], 0.5)


if __name__ == "__main__":
    unittest.main()
