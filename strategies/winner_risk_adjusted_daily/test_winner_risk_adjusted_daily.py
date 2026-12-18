"""Synthetic tests for winner_risk_adjusted_daily. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_risk_adjusted_daily.riskadj import analyze, sortino

DAY = 86_400_000


def frame(nets):
    return pd.DataFrame({"net_pnl": nets,
                         "exit_t": [i * DAY for i in range(len(nets))],
                         "gross_pnl": [n + 1.0 for n in nets],
                         "fees_usd": [1.0] * len(nets)})


class TestRiskAdj(unittest.TestCase):
    def test_steady_gains_pass(self):
        a = analyze(frame([100.0, -20.0] * 100))
        self.assertTrue(a["gate"]["passes"])
        self.assertGreater(a["sortino"], 1.0)

    def test_losing_book_fails_closed(self):
        a = analyze(frame([-100.0, 20.0] * 50))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])

    def test_sortino_no_downside(self):
        self.assertEqual(sortino([10.0, 10.0]), 0.0)

    def test_max_dd_measured(self):
        a = analyze(frame([6000.0, -3000.0, 100.0]))
        self.assertGreater(a["max_dd_pct"], 4.0)

    def test_empty(self):
        a = analyze(frame([]))
        self.assertEqual(a["days"], 0)
        self.assertFalse(a["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
