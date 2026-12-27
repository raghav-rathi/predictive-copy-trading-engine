"""Synthetic tests for winner_kelly_fraction_audit. No cache/network."""

import math
import unittest

import pandas as pd

from strategies.winner_kelly_fraction_audit.kelly_audit import (
    analyze, binary_kelly, growth_rate)

H = 3_600_000
START = 1773525600000


def frame(pnls):
    n = len(pnls)
    return pd.DataFrame({"net_pnl": pnls, "gross_pnl": pnls,
                         "fees_usd": [0.0] * n,
                         "entry_t": [START + i * H for i in range(n)],
                         "exit_t": [START + (i + 1) * H for i in range(n)],
                         "coin": ["BTC"] * n})


class TestBinaryKelly(unittest.TestCase):
    def test_known_values(self):
        self.assertAlmostEqual(binary_kelly(0.5, 2.0), 0.25)
        self.assertAlmostEqual(binary_kelly(0.4, 2.0), 0.1)
        self.assertAlmostEqual(binary_kelly(0.5, 1.0), 0.0)
        self.assertLess(binary_kelly(0.4, 1.0), 0.0)

    def test_bad_inputs_raise(self):
        with self.assertRaises(ValueError):
            binary_kelly(1.5, 2.0)
        with self.assertRaises(ValueError):
            binary_kelly(0.5, 0.0)


class TestGrowthRate(unittest.TestCase):
    def test_zero_f_zero_growth(self):
        self.assertEqual(growth_rate([100.0, -50.0], 0.0), 0.0)

    def test_known_value(self):
        # f=1, pnl=+100 on $100 unit: multiplier 2, log growth ln2.
        self.assertAlmostEqual(growth_rate([100.0], 1.0), math.log(2))
        self.assertAlmostEqual(
            growth_rate([100.0, -50.0], 1.0),
            (math.log(2) + math.log(0.5)) / 2)

    def test_ruin_is_none(self):
        self.assertIsNone(growth_rate([-100.0], 1.0))
        self.assertIsNone(growth_rate([-200.0], 0.6))
        self.assertIsNotNone(growth_rate([-200.0], 0.4))

    def test_empty_none(self):
        self.assertIsNone(growth_rate([], 1.0))


class TestAnalyze(unittest.TestCase):
    def test_positive_book_passes(self):
        # p=0.5, avg win 200, avg loss -100, b=2, f*=0.25 (edge).
        a = analyze(frame([200.0, -100.0] * 25))
        self.assertAlmostEqual(a["win_rate"], 0.5)
        self.assertAlmostEqual(a["payoff_b"], 2.0)
        self.assertAlmostEqual(a["binary_kelly_f_star"], 0.25)
        self.assertGreater(a["growth_at_half_growth_optimal"], 0)
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_negative_book_fails(self):
        a = analyze(frame([50.0, -100.0] * 25))
        self.assertLess(a["binary_kelly_f_star"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_oversized_f_star_fails(self):
        # p=0.9, b=10 -> f*=0.89 > 0.25 gate cap.
        a = analyze(frame([1000.0] * 45 + [-100.0] * 5))
        self.assertGreater(a["binary_kelly_f_star"], 0.25)
        self.assertFalse(a["gate"]["passes"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([200.0, -100.0] * 5))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_grid_and_ruin_threshold(self):
        a = analyze(frame([200.0, -100.0] * 25))
        self.assertGreaterEqual(a["growth_optimal_f"], 0.0)
        self.assertLessEqual(a["growth_optimal_f"], 2.0)
        self.assertAlmostEqual(a["f_ruin_threshold"], 1.0)
        self.assertAlmostEqual(a["half_growth_optimal_f"],
                               a["growth_optimal_f"] / 2)


if __name__ == "__main__":
    unittest.main()
