"""Synthetic tests for winner_loss_concentration. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_loss_concentration.losses import analyze, gini


def frame(nets):
    return pd.DataFrame({"net_pnl": nets,
                         "gross_pnl": [n + 1.0 for n in nets],
                         "fees_usd": [1.0] * len(nets)})


class TestLosses(unittest.TestCase):
    def test_diffuse_losses_pass(self):
        a = analyze(frame([20.0] * 50 + [-10.0] * 100))
        self.assertTrue(a["gate"]["passes"])
        self.assertEqual(a["trades_to_half_gross_losses"], 50)
        self.assertAlmostEqual(a["worst_k"]["worst_10"]["share_of_gross_losses"], 0.10)

    def test_disaster_book_fails(self):
        a = analyze(frame([10.0] * 50 + [-1000.0] + [-1.0] * 49))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["trades_to_half_gross_losses"], 1)

    def test_no_losses_fails_closed(self):
        a = analyze(frame([10.0] * 20))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])

    def test_empty(self):
        a = analyze(frame([]))
        self.assertEqual(a["trades"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_gini_bounds(self):
        self.assertAlmostEqual(gini([5, 5, 5]), 0.0, places=9)
        self.assertGreater(gini([100, 1, 1]), 0.6)

    def test_ex_worst_recovers(self):
        a = analyze(frame([100.0, -50.0, -10.0]))
        self.assertAlmostEqual(a["net_ex_worst"]["ex_worst_5"], 100.0)


if __name__ == "__main__":
    unittest.main()
