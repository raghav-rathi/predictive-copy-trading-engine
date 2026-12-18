"""Synthetic tests for winner_fee_share. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_fee_share.fees import analyze


def frame(rows):
    return pd.DataFrame(rows, columns=["net_pnl", "gross_pnl", "fees_usd"])


class TestFees(unittest.TestCase):
    def test_light_fees_pass(self):
        a = analyze(frame([(99.0, 100.0, 1.0)] * 50))
        self.assertTrue(a["gate"]["passes"])
        self.assertAlmostEqual(a["pooled"]["fee_multiple_to_erase_net"], 100.0)

    def test_heavy_fees_fail(self):
        a = analyze(frame([(60.0, 100.0, 40.0), (-140.0, -100.0, 40.0)] * 25))
        self.assertFalse(a["gate"]["passes"])

    def test_retention_identity(self):
        a = analyze(frame([(90.0, 100.0, 10.0), (-60.0, -50.0, 10.0)]))
        self.assertAlmostEqual(a["pooled"]["net_retention"], 0.6)
        self.assertAlmostEqual(a["pooled"]["fee_share_of_gross_wins"], 0.2)

    def test_negative_gross_fails_closed(self):
        a = analyze(frame([(-110.0, -100.0, 10.0)] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])

    def test_empty(self):
        a = analyze(frame([]))
        self.assertFalse(a["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
