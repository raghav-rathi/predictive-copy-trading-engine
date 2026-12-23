"""Synthetic tests for carry_funding_level_correlation. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_level_correlation.level_correlation import (
    daily_means, pairwise_correlations, pearson, rankdata, spearman)

H = 3_600_000
START = 1775001600000  # 2026-04-01T00:00:00Z


class TestLevelCorrelation(unittest.TestCase):
    def test_pearson_perfect_positive(self):
        x = np.array([1.0, 2.0, 3.0, 4.0])
        self.assertAlmostEqual(pearson(x, 2.0 * x + 1.0), 1.0)

    def test_pearson_perfect_negative(self):
        x = np.array([1.0, 2.0, 3.0, 4.0])
        self.assertAlmostEqual(pearson(x, -x), -1.0)

    def test_pearson_known_value(self):
        # corr([1,2,3],[1,2,4]) = 3/sqrt(28/3)... exact: cov sum 3,
        # norms sqrt(2)*sqrt(14/3) -> 3/sqrt(28/3).
        self.assertAlmostEqual(
            pearson([1, 2, 3], [1, 2, 4]), 3.0 / np.sqrt(28.0 / 3.0))

    def test_pearson_constant_is_none(self):
        self.assertIsNone(pearson([1, 1, 1], [1, 2, 3]))
        self.assertIsNone(pearson([1], [2]))

    def test_rankdata_ties_averaged(self):
        self.assertTrue(np.allclose(
            rankdata([10.0, 20.0, 20.0, 40.0]), [1.0, 2.5, 2.5, 4.0]))

    def test_spearman_monotone_nonlinear(self):
        x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        self.assertAlmostEqual(spearman(x, x ** 3), 1.0)
        # Pearson sees the curvature, Spearman does not.
        self.assertLess(pearson(x, x ** 3), 0.99)

    def test_spearman_known_value(self):
        # ranks x=[1,2,3,4], y=[1,3,2,4]: corr = 0.8 exactly.
        self.assertAlmostEqual(spearman([1, 2, 3, 4], [1, 3, 2, 4]), 0.8)

    def test_daily_means_complete_days_only(self):
        # 1 full day at 1e-4/2e-4, then 5 stray hours next day.
        t = np.concatenate([START + np.arange(24) * H,
                            START + (24 + np.arange(5)) * H])
        rates = np.column_stack([np.full(29, 1e-4),
                                 np.concatenate([np.full(24, 2e-4),
                                                 np.full(5, 9e-4)])])
        n, daily = daily_means(t, rates)
        self.assertEqual(n, 1)
        self.assertTrue(np.allclose(daily[0], [1e-4, 2e-4]))

    def test_daily_means_empty(self):
        n, daily = daily_means(np.array([], dtype=np.int64),
                               np.empty((0, 3)))
        self.assertEqual(n, 0)
        self.assertEqual(daily.shape, (0, 3))

    def test_pairwise_keys_and_values(self):
        rng = np.random.default_rng(7)
        base = rng.normal(size=500)
        m = np.column_stack([base, base + 0.01 * rng.normal(size=500),
                             rng.normal(size=500)])
        out = pairwise_correlations(("BTC", "ETH", "HYPE"), m)
        self.assertEqual(set(out), {"BTC-ETH", "BTC-HYPE", "ETH-HYPE"})
        self.assertGreater(out["BTC-ETH"]["pearson"], 0.99)
        self.assertLess(abs(out["BTC-HYPE"]["pearson"]), 0.15)
        self.assertEqual(out["BTC-ETH"]["n"], 500)


if __name__ == "__main__":
    unittest.main()
