"""Synthetic tests for winner_payoff_asymmetry. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_payoff_asymmetry.payoff import analyze, payoff_stats


def frame(nets):
    return pd.DataFrame({"net_pnl": nets,
                         "gross_pnl": [n + 1.0 for n in nets],
                         "fees_usd": [1.0] * len(nets)})


class TestPayoff(unittest.TestCase):
    def test_strong_asymmetry_passes(self):
        a = analyze(frame([200.0] * 40 + [-50.0] * 60))
        self.assertTrue(a["gate"]["passes"])
        self.assertAlmostEqual(a["pooled"]["payoff_ratio"], 4.0)

    def test_coin_flip_fails(self):
        a = analyze(frame([50.0] * 50 + [-50.0] * 50))
        self.assertFalse(a["gate"]["passes"])
        self.assertAlmostEqual(a["pooled"]["kelly_fraction"], 0.0)

    def test_breakeven_identity(self):
        s = payoff_stats([100.0, -50.0, -50.0])
        self.assertAlmostEqual(s["breakeven_win_rate"], 1.0 / 3.0)

    def test_no_losses_fails_closed(self):
        a = analyze(frame([10.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])

    def test_empty(self):
        self.assertFalse(analyze(frame([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
