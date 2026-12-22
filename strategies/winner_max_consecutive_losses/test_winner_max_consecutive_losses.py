"""Synthetic tests for winner_max_consecutive_losses. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_max_consecutive_losses.max_consecutive_losses import (
    analyze, find_streaks, streak_stats)

H = 3_600_000
START = 1773525600000


def frame(pnls, underlying=None):
    n = len(pnls)
    df = pd.DataFrame({"net_pnl": pnls, "gross_pnl": pnls,
                       "fees_usd": [0.0] * n,
                       "entry_t": [START + i * H for i in range(n)],
                       "exit_t": [START + (i + 1) * H for i in range(n)],
                       "coin": ["BTC"] * n})
    if underlying:
        df["underlying"] = underlying
    return df


def exits(n):
    return np.array([START + (i + 1) * H for i in range(n)], dtype=float)


class TestMaxConsecutiveLosses(unittest.TestCase):
    def test_find_streaks_and_zero_breaks(self):
        pnl = np.array([-1., -2., 0., -3., 5., 6., -1.])
        losing = find_streaks(pnl, -1)
        self.assertEqual([s["length"] for s in losing], [2, 1, 1])
        self.assertEqual(losing[0]["pnl_usd"], -3.0)
        winning = find_streaks(pnl, +1)
        self.assertEqual([s["length"] for s in winning], [1, 1, 2][2:])
        self.assertEqual(find_streaks(np.array([]), -1), [])

    def test_longest_vs_worst_drawdown_differ(self):
        # Longest streak: 6 x -$10 = -$60. Worst $: 2 x -$100.
        pnl = np.array([50.] + [-10.] * 6 + [50., -100., -100., 50.])
        s = streak_stats(pnl, exits(len(pnl)))
        self.assertEqual(s["longest_losing_streak"], 6)
        self.assertEqual(s["longest_losing_streak_pnl_usd"], -60.0)
        self.assertEqual(s["worst_streak_drawdown_usd"], 200.0)
        self.assertEqual(s["worst_streak_length"], 2)
        self.assertEqual(s["losing_streaks_ge5"], 1)

    def test_recovery_trades_and_days(self):
        # Peak +100, worst streak -60 (equity 40), then +30,+30
        # regains 100 after 2 trades; exits hourly.
        pnl = np.array([100., -30., -30., 30., 30., 10.])
        s = streak_stats(pnl, exits(len(pnl)))
        r = s["recovery_after_worst_streak"]
        self.assertTrue(r["recovered"])
        self.assertEqual(r["pre_streak_peak_usd"], 100.0)
        self.assertEqual(r["streak_end_equity_usd"], 40.0)
        self.assertEqual(r["recovery_trades"], 2)
        self.assertAlmostEqual(r["recovery_days"], 2 * H / 86_400_000)

    def test_never_recovers(self):
        pnl = np.array([100., -30., -30., 10., -5.])
        r = streak_stats(pnl, exits(len(pnl)))["recovery_after_worst_streak"]
        self.assertFalse(r["recovered"])
        self.assertIsNone(r["recovery_trades"])
        self.assertIsNone(r["recovery_days"])

    def test_winning_streak_context(self):
        pnl = np.array([10.] * 7 + [-5.] + [20.] * 3)
        s = streak_stats(pnl, exits(len(pnl)))
        self.assertEqual(s["longest_winning_streak"], 7)
        self.assertEqual(s["longest_winning_streak_pnl_usd"], 70.0)
        self.assertEqual(s["winning_streaks_ge5"], 1)
        self.assertEqual(s["longest_losing_streak"], 1)

    def test_mild_book_passes_gate(self):
        rng = np.random.default_rng(3)
        a = analyze(frame(list(rng.normal(30.0, 60.0, 400))))
        self.assertLessEqual(a["gate"]["longest_losing_streak"], 10)
        self.assertLessEqual(a["gate"]["worst_streak_drawdown_usd"], 1500.0)
        self.assertTrue(a["gate"]["passes"])

    def test_long_streak_fails_gate(self):
        pnl = [50.0] * 20 + [-10.0] * 11 + [50.0] * 20
        a = analyze(frame(pnl))
        self.assertEqual(a["gate"]["longest_losing_streak"], 11)
        self.assertFalse(a["gate"]["passes"])

    def test_expensive_streak_fails_gate(self):
        pnl = [100.0] * 20 + [-400.0] * 4 + [100.0] * 20
        a = analyze(frame(pnl))
        self.assertEqual(a["gate"]["worst_streak_drawdown_usd"], 1600.0)
        self.assertFalse(a["gate"]["passes"])

    def test_exit_order_and_underlying_split(self):
        rng = np.random.default_rng(2)
        pnls = list(rng.normal(20.0, 100.0, 120))
        df = frame(pnls, ["day_of_week_effect", "hammer"] * 60)
        shuffled = df.sample(frac=1.0, random_state=1).reset_index(drop=True)
        a, b = analyze(df), analyze(shuffled)
        self.assertEqual(a["gate"], b["gate"])
        self.assertEqual(a["by_underlying"]["hammer"]["trades"], 60)

    def test_too_few_fails_closed_and_empty(self):
        a = analyze(frame([10.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertFalse(analyze(frame([]))["gate"]["passes"])
        s = streak_stats(np.array([]), np.array([]))
        self.assertEqual(s["longest_losing_streak"], 0)
        self.assertEqual(s["worst_streak_drawdown_usd"], 0.0)


if __name__ == "__main__":
    unittest.main()
