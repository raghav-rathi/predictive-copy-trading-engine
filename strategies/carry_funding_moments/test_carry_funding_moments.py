"""Synthetic tests for carry_funding_moments.

No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_moments.funding_moments import (
    evaluate_gate, longest_negative_run, moments,
    summarize_series, top_income_share)


class TestMoments(unittest.TestCase):
    def test_symmetric_series(self):
        m = moments(np.array([-1.0, 0.0, 1.0]))
        self.assertAlmostEqual(m["mean"], 0.0)
        self.assertAlmostEqual(m["std"], np.sqrt(2 / 3))
        self.assertAlmostEqual(m["skew"], 0.0)
        # m4 = 2/3, m2 = 2/3 -> kurt 1.5, excess -1.5
        self.assertAlmostEqual(m["excess_kurtosis"], -1.5)

    def test_right_skew(self):
        m = moments(np.array([0.0, 0.0, 0.0, 4.0]))
        self.assertAlmostEqual(m["mean"], 1.0)
        self.assertGreater(m["skew"], 0.0)

    def test_constant_series(self):
        m = moments(np.full(10, 2.0))
        self.assertEqual(m["std"], 0.0)
        self.assertEqual(m["skew"], 0.0)
        self.assertEqual(m["excess_kurtosis"], 0.0)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            moments(np.array([]))


class TestTopShare(unittest.TestCase):
    def test_uniform_series(self):
        x = np.ones(100)
        self.assertAlmostEqual(top_income_share(x, 0.10), 0.10)
        self.assertAlmostEqual(top_income_share(x, 0.01), 0.01)

    def test_spike_series(self):
        x = np.concatenate([np.zeros(99), [100.0]])
        self.assertAlmostEqual(top_income_share(x, 0.01), 1.0)
        self.assertAlmostEqual(top_income_share(x, 0.10), 1.0)

    def test_negatives_raise_share(self):
        # top-1 of [10, -5, ...]: net total < gross top
        x = np.array([10.0] + [0.0] * 8 + [-5.0])
        self.assertAlmostEqual(top_income_share(x, 0.10), 2.0)

    def test_ceil_k(self):
        # n=15, frac=0.10 -> k=2 of ones -> 2/15
        self.assertAlmostEqual(
            top_income_share(np.ones(15), 0.10), 2 / 15)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            top_income_share(np.ones(10), 0.0)
        with self.assertRaises(ValueError):
            top_income_share(np.array([1.0, -1.0]), 0.5)


class TestNegativeRun(unittest.TestCase):
    def test_runs(self):
        x = np.array([1.0, -1.0, -2.0, 0.0, -1.0, -1.0, -1.0, 2.0])
        self.assertEqual(longest_negative_run(x), 3)

    def test_none_and_all(self):
        self.assertEqual(longest_negative_run(np.ones(5)), 0)
        self.assertEqual(longest_negative_run(-np.ones(5)), 5)
        self.assertEqual(longest_negative_run(np.array([])), 0)


class TestSummaryAndGate(unittest.TestCase):
    def test_summary_fields(self):
        s = summarize_series(np.linspace(-1.0, 2.0, 101) * 1e-4)
        self.assertEqual(s["n_hours"], 101)
        self.assertAlmostEqual(s["quantiles"]["p50"], 0.5e-4)
        self.assertAlmostEqual(s["share_hours_negative"], 34 / 101)
        self.assertEqual(s["longest_negative_run_hours"], 34)

    def test_gate_pass_and_boundary(self):
        self.assertTrue(evaluate_gate(
            {"top_decile_income_share": 0.49})["passes"])
        self.assertFalse(evaluate_gate(
            {"top_decile_income_share": 0.50})["passes"])
        self.assertFalse(evaluate_gate(
            {"top_decile_income_share": 0.80})["passes"])


if __name__ == "__main__":
    unittest.main()
