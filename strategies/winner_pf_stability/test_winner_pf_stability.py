"""Synthetic tests for winner_pf_stability. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_pf_stability.pf_stability import (
    analyze, profit_factor,
)


def frame(nets, exit_ts=None):
    n = len(nets)
    return pd.DataFrame({
        "net_pnl": nets,
        "gross_pnl": [x + 1.0 for x in nets],
        "fees_usd": [1.0] * n,
        "entry_t": [i * 3600000 for i in range(n)],
        "exit_t": exit_ts if exit_ts is not None
        else [(i + 1) * 3600000 for i in range(n)],
    })


class TestProfitFactor(unittest.TestCase):
    def test_basic(self):
        self.assertAlmostEqual(profit_factor([30.0, -10.0, -20.0]), 1.0)
        self.assertAlmostEqual(profit_factor([60.0, -10.0]), 6.0)

    def test_no_losses_inf_no_wins_zero(self):
        self.assertEqual(profit_factor([5.0, 5.0]), float("inf"))
        self.assertEqual(profit_factor([-5.0]), 0.0)
        self.assertEqual(profit_factor([]), 0.0)
        self.assertEqual(profit_factor([0.0, 0.0]), 0.0)


class TestRollingGate(unittest.TestCase):
    def test_stable_book_passes(self):
        # Repeating +30,+30,-10: every 60-trade window PF ~6.
        a = analyze(frame([30.0, 30.0, -10.0] * 100))
        self.assertTrue(a["gate"]["passes"])
        self.assertEqual(a["rolling"]["n_windows"], 25)
        self.assertEqual(a["rolling"]["share_pf_gt_1"], 1.0)
        self.assertGreaterEqual(a["rolling"]["median_pf"], 1.2)
        self.assertGreater(a["rolling"]["min_pf"], 1.0)

    def test_one_lucky_stretch_fails(self):
        # First half all wins, second half all losses: overall PF
        # is 1.0 and most late windows are underwater.
        a = analyze(frame([20.0] * 150 + [-20.0] * 150))
        self.assertFalse(a["gate"]["passes"])
        self.assertLess(a["rolling"]["share_pf_gt_1"], 0.70)
        self.assertLess(a["rolling"]["median_pf"], 1.2)
        self.assertEqual(a["rolling"]["min_pf"], 0.0)

    def test_all_wins_inf_handled(self):
        a = analyze(frame([10.0] * 120))
        self.assertTrue(a["gate"]["passes"])
        self.assertTrue(a["overall_pf_is_inf"])
        self.assertIsNone(a["overall_profit_factor"])
        self.assertTrue(a["rolling"]["median_pf_is_inf"])
        self.assertEqual(a["rolling"]["share_pf_gt_1"], 1.0)

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([10.0, -1.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertEqual(a["rolling"]["n_windows"], 0)

    def test_empty(self):
        a = analyze(frame([]))
        self.assertEqual(a["trades"], 0)
        self.assertFalse(a["gate"]["passes"])


class TestQuartersAndExTop(unittest.TestCase):
    def test_exit_order_not_input_order(self):
        # Input shuffled; exit_t defines order: first quarter wins.
        nets = [-10.0] * 60 + [30.0] * 60
        exit_ts = [(i + 61) * 3600000 for i in range(60)] + \
                  [(i + 1) * 3600000 for i in range(60)]
        a = analyze(frame(nets, exit_ts=exit_ts))
        q = a["quarters_exit_order"]
        self.assertTrue(q[0]["pf_is_inf"])       # all wins first
        self.assertEqual(q[3]["profit_factor"], 0.0)  # all losses last

    def test_quarters_partition(self):
        a = analyze(frame([30.0, -10.0] * 60))
        self.assertEqual(sum(q["trades"] for q in a["quarters_exit_order"]),
                         120)
        for q in a["quarters_exit_order"]:
            self.assertAlmostEqual(q["profit_factor"], 3.0)

    def test_ex_top5_wins(self):
        nets = [1000.0] * 5 + [10.0] * 55 + [-10.0] * 60
        a = analyze(frame(nets))
        e = a["ex_top_wins"]
        self.assertEqual(e["removed_wins"], 5)
        self.assertAlmostEqual(e["removed_usd"], 5000.0)
        self.assertAlmostEqual(e["profit_factor"], 550.0 / 600.0)
        self.assertLess(e["profit_factor"], a["overall_profit_factor"])


if __name__ == "__main__":
    unittest.main()
