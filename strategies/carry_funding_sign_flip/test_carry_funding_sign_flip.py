"""Synthetic tests for carry_funding_sign_flip. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_sign_flip.signflip import (
    analyze_series, run_lengths)


class TestSignFlip(unittest.TestCase):
    def test_run_lengths(self):
        self.assertEqual(run_lengths([1, 1, -1, 1]),
                         [(1, 2), (-1, 1), (1, 1)])
        self.assertEqual(run_lengths([]), [])

    def test_always_positive(self):
        a = analyze_series("X", np.arange(48), np.full(48, 0.0001))
        self.assertEqual(a["positive_share"], 1.0)
        self.assertEqual(a["flips"], 0)
        self.assertEqual(a["max_positive_run_h"], 48)

    def test_alternating(self):
        r = np.array([0.0001, -0.0001] * 24)
        a = analyze_series("X", np.arange(48), r)
        self.assertAlmostEqual(a["positive_share"], 0.5)
        self.assertEqual(a["median_positive_run_h"], 1.0)
        self.assertGreater(a["flips_per_day"], 20)

    def test_long_runs(self):
        r = np.concatenate([np.full(72, 0.0001), np.full(24, -0.0001)])
        a = analyze_series("X", np.arange(96), r)
        self.assertEqual(a["median_positive_run_h"], 72.0)
        self.assertEqual(a["max_negative_run_h"], 24)


if __name__ == "__main__":
    unittest.main()
