"""Synthetic tests for carry_funding_coin_leadlag. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_coin_leadlag.leadlag import (
    analyze_pair, cross_corr, funding_changes)

H = 3_600_000


class TestLeadLag(unittest.TestCase):
    def test_changes_skip_gaps(self):
        t = np.array([0, 1, 3, 4]) * H
        tc, d = funding_changes(t, np.array([0.0, 1.0, 5.0, 6.0]))
        self.assertEqual(tc.tolist(), [H, 4 * H])
        self.assertEqual(d.tolist(), [1.0, 1.0])

    def test_known_lead_detected(self):
        rng = np.random.default_rng(7)
        n = 2000
        x = rng.normal(size=n)
        y = np.zeros(n); y[3:] = x[:-3]  # x leads y by 3h
        t = np.arange(n) * H
        cc = cross_corr(t, x, y, lags=range(-6, 7))
        self.assertAlmostEqual(cc[3], 1.0, places=6)
        self.assertLess(abs(cc[0]), 0.1)

    def test_contemporaneous_only(self):
        rng = np.random.default_rng(3)
        n = 4000
        x = rng.normal(size=n)
        y = x + 0.1 * rng.normal(size=n)
        # Feed levels whose diffs are x, y (approx via cumsum).
        t = np.arange(n + 1) * H
        p = analyze_pair("A->B", t, np.concatenate([[0], np.cumsum(x)]),
                         np.concatenate([[0], np.cumsum(y)]))
        self.assertGreater(p["contemporaneous_rho"], 0.99)
        self.assertLess(p["max_abs_lagged_rho"], 0.1)

    def test_independent_series_no_lead(self):
        rng = np.random.default_rng(11)
        n = 4000
        t = np.arange(n) * H
        cc = cross_corr(t, rng.normal(size=n),
                        rng.normal(size=n), lags=range(-24, 25))
        self.assertLess(max(abs(v) for v in cc.values()), 0.1)


if __name__ == "__main__":
    unittest.main()
