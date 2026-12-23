"""Synthetic tests for carry_funding_acf_decay. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_acf_decay.acf_decay import (
    acf, acf_curve, analyze_series, half_life)


class TestAcfDecay(unittest.TestCase):
    def test_acf_linear_trend_near_one(self):
        x = np.arange(1000, dtype=float)
        self.assertAlmostEqual(acf(x, 1), 1.0, places=6)
        self.assertAlmostEqual(acf(x, 24), 1.0, places=6)

    def test_acf_alternating_lag1_negative(self):
        x = np.tile([1.0, -1.0], 500)
        self.assertAlmostEqual(acf(x, 1), -1.0, places=6)
        self.assertAlmostEqual(acf(x, 2), 1.0, places=6)

    def test_acf_white_noise_near_zero(self):
        rng = np.random.default_rng(11)
        x = rng.normal(size=20000)
        self.assertLess(abs(acf(x, 24)), 0.03)

    def test_acf_ar1_recovers_phi(self):
        rng = np.random.default_rng(3)
        phi, n = 0.9, 20000
        x = np.empty(n)
        x[0] = 0.0
        eps = rng.normal(size=n)
        for i in range(1, n):
            x[i] = phi * x[i - 1] + eps[i]
        self.assertAlmostEqual(acf(x, 1), phi, delta=0.02)
        self.assertAlmostEqual(acf(x, 24), phi ** 24, delta=0.03)

    def test_acf_constant_and_short_are_none(self):
        self.assertIsNone(acf(np.ones(100), 1))
        self.assertIsNone(acf(np.array([1.0, 2.0]), 5))
        self.assertIsNone(acf(np.arange(10.0), 0))

    def test_half_life_interpolation(self):
        # 1h:0.8, 6h:0.4 -> crossing at 1 + (0.3/0.4)*5 = 4.75h.
        self.assertAlmostEqual(half_life({1: 0.8, 6: 0.4}), 4.75)

    def test_half_life_anchor_segment(self):
        # Lag-1 already below 0.5: interpolate from (0, 1.0).
        self.assertAlmostEqual(half_life({1: 0.25}), 2.0 / 3.0)

    def test_half_life_never_crosses_is_none(self):
        self.assertIsNone(half_life({1: 0.99, 168: 0.6}))
        self.assertIsNone(half_life({}))

    def test_half_life_exact_half(self):
        self.assertAlmostEqual(half_life({1: 0.9, 6: 0.5}), 6.0)

    def test_analyze_series_shape_and_apr(self):
        rng = np.random.default_rng(5)
        x = 1e-4 + 1e-5 * rng.normal(size=5000)
        a = analyze_series("X", x)
        self.assertEqual(set(a["acf"]),
                         {"1", "6", "12", "24", "48", "72", "168"})
        self.assertAlmostEqual(a["apr_pct"], 87.6, delta=1.0)
        self.assertEqual(a["hours"], 5000)
        self.assertTrue(a["half_life_label"].endswith("h"))

    def test_acf_curve_keys(self):
        curve = acf_curve(np.arange(500.0), lags=(1, 24))
        self.assertEqual(set(curve), {1, 24})


if __name__ == "__main__":
    unittest.main()
