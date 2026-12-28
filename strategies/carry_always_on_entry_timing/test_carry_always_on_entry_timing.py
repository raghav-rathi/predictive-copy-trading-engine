"""Synthetic tests for carry_always_on_entry_timing.

No cache/network."""

import unittest

import numpy as np

from strategies.carry_always_on_entry_timing.entry_timing import (
    distribution_stats, evaluate_gate, horizon_aprs, start_indices)

NOTIONAL = 30_000.0


class TestStartIndices(unittest.TestCase):
    def test_daily_steps_full_horizon_only(self):
        starts = start_indices(6928, 1440, 24)
        self.assertEqual(starts[0], 0)
        self.assertEqual(starts[-1], 5472)   # last + 1440 <= 6928
        self.assertEqual(len(starts), 229)
        self.assertTrue(np.all(np.diff(starts) == 24))

    def test_exact_fit_and_too_short(self):
        self.assertEqual(start_indices(1440, 1440, 24).tolist(), [0])
        self.assertEqual(len(start_indices(1439, 1440, 24)), 0)

    def test_invalid_args(self):
        with self.assertRaises(ValueError):
            start_indices(1000, 0, 24)
        with self.assertRaises(ValueError):
            start_indices(1000, 100, 0)


class TestHorizonAprs(unittest.TestCase):
    def test_constant_funding_arithmetic(self):
        # 1.25e-5/hr for a 60d hold: gross APR 1.25e-5*8760,
        # minus 2% drag, minus 9bp spread over 60/365 yr
        rates = np.full(2000, 1.25e-5)
        starts, aprs = horizon_aprs(rates, 1440, 24, 9.0, 0.02, NOTIONAL)
        expected = (1.25e-5 * 8760 - 0.02
                    - 0.0009 / (1440 / 8760))
        self.assertTrue(np.allclose(aprs, expected))
        self.assertEqual(len(starts), len(aprs))

    def test_entry_timing_matters(self):
        # rich first 60d, zero after: first start beats last
        rates = np.concatenate([np.full(1440, 3e-5),
                                np.zeros(1440)])
        _, aprs = horizon_aprs(rates, 1440, 24)
        self.assertGreater(aprs[0], aprs[-1])
        self.assertLess(aprs[-1], 0.0)       # drag+fees only

    def test_taker_costs_more(self):
        rates = np.full(3000, 1.25e-5)
        _, maker = horizon_aprs(rates, 1440, 24, 9.0)
        _, taker = horizon_aprs(rates, 1440, 24, 11.0)
        self.assertTrue(np.all(taker < maker))
        self.assertAlmostEqual(float((maker - taker)[0]),
                               0.0002 / (1440 / 8760))

    def test_no_starts_when_window_short(self):
        starts, aprs = horizon_aprs(np.zeros(100), 1440, 24)
        self.assertEqual((len(starts), len(aprs)), (0, 0))


class TestDistributionStats(unittest.TestCase):
    def test_percentiles_and_fractions(self):
        aprs = np.array([-0.01, 0.0, 0.02, 0.045, 0.06, 0.10])
        s = distribution_stats(aprs)
        self.assertEqual(s["n_starts"], 6)
        self.assertAlmostEqual(s["median_apr"], 0.0325)
        self.assertAlmostEqual(s["min_apr"], -0.01)
        self.assertAlmostEqual(s["max_apr"], 0.10)
        self.assertAlmostEqual(s["frac_ge_gate"], 3 / 6)
        self.assertAlmostEqual(s["frac_le_zero"], 2 / 6)
        self.assertLessEqual(s["p10_apr"], s["p25_apr"])
        self.assertLessEqual(s["p75_apr"], s["p90_apr"])

    def test_empty(self):
        s = distribution_stats(np.empty(0))
        self.assertEqual(s["n_starts"], 0)
        self.assertIsNone(s["median_apr"])
        self.assertIsNone(s["frac_ge_gate"])


class TestGate(unittest.TestCase):
    def test_pass(self):
        g = evaluate_gate({"median_apr": 0.05, "p10_apr": 0.001})
        self.assertTrue(g["passes"])

    def test_fail_on_median(self):
        g = evaluate_gate({"median_apr": 0.044, "p10_apr": 0.01})
        self.assertFalse(g["passes"])

    def test_fail_on_p10_boundary(self):
        # p10 must be strictly > 0
        g = evaluate_gate({"median_apr": 0.06, "p10_apr": 0.0})
        self.assertFalse(g["passes"])

    def test_fail_on_empty(self):
        g = evaluate_gate(distribution_stats(np.empty(0)))
        self.assertFalse(g["passes"])


if __name__ == "__main__":
    unittest.main()
