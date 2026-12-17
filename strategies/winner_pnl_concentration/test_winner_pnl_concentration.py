"""Synthetic tests for winner_pnl_concentration. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_pnl_concentration.concentration import (
    analyze, gini, herfindahl)


def frame(nets):
    return pd.DataFrame({
        "net_pnl": nets,
        "gross_pnl": [n + 1.0 for n in nets],
        "fees_usd": [1.0] * len(nets)})


class TestConcentration(unittest.TestCase):
    def test_gini_equal_and_extreme(self):
        self.assertAlmostEqual(gini([10, 10, 10, 10]), 0.0, places=9)
        self.assertGreater(gini([100, 1, 1, 1]), 0.7)
        self.assertEqual(gini([]), 0.0)
        self.assertEqual(gini([-5, -1]), 0.0)

    def test_herfindahl_bounds(self):
        self.assertAlmostEqual(herfindahl([1, 1, 1, 1]), 0.25)
        self.assertAlmostEqual(herfindahl([100]), 1.0)
        self.assertEqual(herfindahl([]), 0.0)

    def test_broad_book_passes(self):
        a = analyze(frame([10.0] * 100))
        self.assertTrue(a["gate"]["passes"])
        self.assertEqual(a["trades_to_half_net"], 50)
        self.assertAlmostEqual(a["top_k"]["top_10"]["share_of_net"], 0.10)

    def test_concentrated_book_fails(self):
        a = analyze(frame([1000.0] + [1.0] * 99))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["trades_to_half_net"], 1)
        self.assertLess(a["net_ex_top"]["ex_top_5"], 100.0)

    def test_losing_book_fails_closed(self):
        a = analyze(frame([-10.0] * 50))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])

    def test_empty(self):
        a = analyze(frame([]))
        self.assertEqual(a["trades"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_shares_can_exceed_one_with_losses(self):
        a = analyze(frame([100.0] * 10 + [-90.0] * 10))
        self.assertGreater(a["top_k"]["top_10"]["share_of_net"], 1.0)


if __name__ == "__main__":
    unittest.main()
