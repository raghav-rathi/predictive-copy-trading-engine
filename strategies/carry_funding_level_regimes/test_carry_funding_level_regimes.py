"""Synthetic tests for carry_funding_level_regimes. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_level_regimes.level_regimes import (
    analyze_series, expanding_quintiles, regime_samples)

H = 3_600_000


class TestLevelRegimes(unittest.TestCase):
    def test_expanding_quintiles_causal(self):
        x = np.arange(100, dtype=float)  # strictly rising
        q = expanding_quintiles(x, min_history=30)
        self.assertTrue((q[:30] == -1).all())
        # Rising series: each new point beats all priors -> Q5.
        self.assertTrue((q[30:] == 4).all())
        q2 = expanding_quintiles(x[::-1].copy(), min_history=30)
        self.assertTrue((q2[30:] == 0).all())  # always new low

    def test_regime_samples_no_lookahead_spans(self):
        n = 24 * 30
        t = np.arange(n) * H
        r = np.full(n, 1e-4); r[24 * 14:] = 3e-4
        trail, fwd = regime_samples(t, r)
        self.assertTrue(len(trail) > 0)
        # First sample (i=168): trailing all 1e-4.
        self.assertAlmostEqual(trail[0], 1e-4)
        # Last forward window is all 3e-4.
        self.assertAlmostEqual(fwd[-1], 3e-4)

    def test_gap_rejects_sample(self):
        n = 24 * 30
        t = np.arange(n) * H
        t[24 * 15:] += H  # one-hour hole mid-series
        trail, _ = regime_samples(t, np.full(n, 1e-4))
        full, _ = regime_samples(np.arange(n) * H,
                                 np.full(n, 1e-4))
        self.assertLess(len(trail), len(full))

    def test_persistent_series_spread_positive(self):
        # Funding level steps up halfway and stays: high
        # trailing quintile should see high forward funding.
        n = 24 * 200
        t = np.arange(n) * H
        r = np.where(np.arange(n) < n // 2, 0.0, 2e-4)
        a = analyze_series("X", t, r)
        self.assertGreater(a["q5_minus_q1_forward_apr_pp"], 0)
        self.assertEqual(a["samples_assigned"],
                         a["samples_total"] - 30)


if __name__ == "__main__":
    unittest.main()
