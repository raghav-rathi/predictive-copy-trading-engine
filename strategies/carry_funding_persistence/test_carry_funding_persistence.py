"""Unit tests for carry_funding_persistence (synthetic, no network)."""
import unittest

import numpy as np

from strategies.carry_funding_persistence.persistence import (
    analyze_coin, autocorr, episodes, sign_runs)


class TestPersistence(unittest.TestCase):
    def test_episodes_non_overlapping(self):
        rates = np.full(24 + 168 * 3, 0.0001)  # always above trigger
        eps = episodes(rates)
        self.assertEqual(len(eps), 3)
        self.assertAlmostEqual(eps[0][1], 0.0001)

    def test_no_trigger_no_episodes(self):
        rates = np.full(1000, -0.0001)
        self.assertEqual(episodes(rates), [])

    def test_sign_runs(self):
        r = sign_runs(np.array([1, 1, -1, 1, 1, 1, -1], dtype=float))
        self.assertEqual(r["positive_runs"], 2)
        self.assertEqual(r["max_positive_run_h"], 3)

    def test_autocorr_constant_series(self):
        self.assertEqual(autocorr(np.ones(100), 24), 0.0)

    def test_analyze_coin_shape(self):
        rates = np.full(24 + 168 * 2, 0.0001)
        res = analyze_coin(np.arange(len(rates)), rates)
        self.assertEqual(res["episodes"], 2)
        self.assertGreater(res["conditional_fwd_apr_pct"], 0)


if __name__ == "__main__":
    unittest.main()
