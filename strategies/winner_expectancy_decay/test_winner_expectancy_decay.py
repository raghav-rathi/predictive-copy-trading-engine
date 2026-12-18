"""Synthetic tests for winner_expectancy_decay. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_expectancy_decay.decay import analyze, ols_slope


def frame(nets):
    return pd.DataFrame({"net_pnl": nets, "exit_t": range(len(nets)),
                         "gross_pnl": [n + 1.0 for n in nets],
                         "fees_usd": [1.0] * len(nets)})


class TestDecay(unittest.TestCase):
    def test_flat_book_passes(self):
        a = analyze(frame([30.0] * 90))
        self.assertTrue(a["gate"]["passes"])
        self.assertAlmostEqual(a["gate"]["last_over_first"], 1.0)

    def test_collapsed_book_fails(self):
        a = analyze(frame([90.0] * 30 + [30.0] * 30 + [-10.0] * 30))
        self.assertFalse(a["gate"]["passes"])
        self.assertLess(a["slope_usd_per_100_trades"], 0)

    def test_slope_sign(self):
        s, _ = ols_slope([0.0, 10.0, 20.0, 30.0])
        self.assertAlmostEqual(s, 10.0)
        s, _ = ols_slope([30.0, 20.0, 10.0, 0.0])
        self.assertAlmostEqual(s, -10.0)

    def test_first_negative_fails_closed(self):
        a = analyze(frame([-10.0] * 30 + [50.0] * 60))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])

    def test_empty(self):
        a = analyze(frame([]))
        self.assertEqual(a["trades"], 0)
        self.assertFalse(a["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
