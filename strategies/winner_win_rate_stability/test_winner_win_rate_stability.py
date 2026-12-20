"""Synthetic tests for winner_win_rate_stability. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_win_rate_stability.stability import (
    analyze, breakeven_win_rate, rolling_win_rates)

H = 3_600_000
START = 1773525600000


def frame(pnls, coin=None, underlying=None):
    n = len(pnls)
    df = pd.DataFrame({"net_pnl": pnls, "gross_pnl": pnls,
                       "fees_usd": [0.0] * n,
                       "entry_t": [START + i * H for i in range(n)],
                       "exit_t": [START + (i + 1) * H for i in range(n)],
                       "coin": coin or ["BTC"] * n})
    if underlying:
        df["underlying"] = underlying
    return df


class TestStability(unittest.TestCase):
    def test_breakeven_math(self):
        be = breakeven_win_rate(np.array([200.0, -100.0]))
        self.assertAlmostEqual(be["payoff_ratio"], 2.0)
        self.assertAlmostEqual(be["breakeven_win_rate"], 1 / 3)

    def test_stable_book_passes(self):
        # 50% wins, payoff 2 -> breakeven 33%, every window 50%.
        a = analyze(frame([200.0, -100.0] * 60))
        self.assertTrue(a["gate"]["passes"])
        self.assertAlmostEqual(a["rolling"]["min_win_rate"], 0.5)
        self.assertEqual(a["rolling"]["n_windows"], 7)  # 120, w60 s10

    def test_collapsing_book_fails(self):
        pnls = [200.0] * 60 + [-100.0] * 60
        a = analyze(frame(pnls))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["rolling"]["min_win_rate"], 0.0)
        self.assertGreater(a["rolling"]["frac_below_breakeven"], 0)
        self.assertEqual(a["quarters"][0]["win_rate"], 1.0)
        self.assertEqual(a["quarters"][3]["win_rate"], 0.0)

    def test_rolling_windows_overlap_step(self):
        roll = rolling_win_rates(np.array([1.0] * 100))
        self.assertEqual([r["start_idx"] for r in roll], [0, 10, 20, 30, 40])
        self.assertEqual(rolling_win_rates(np.array([1.0] * 59)), [])

    def test_quarters_coins_underlyings(self):
        pnls = [200.0, -100.0] * 60
        df = frame(pnls, coin=["BTC", "ETH"] * 60,
                   underlying=["day_of_week_effect", "hammer"] * 60)
        a = analyze(df)
        self.assertEqual(len(a["quarters"]), 4)
        self.assertEqual(sum(q["trades"] for q in a["quarters"]), 120)
        self.assertEqual(a["by_coin"]["BTC"]["win_rate"], 1.0)
        self.assertEqual(a["by_coin"]["ETH"]["win_rate"], 0.0)
        self.assertEqual(a["by_underlying"]["hammer"]["trades"], 60)

    def test_too_few_fails_closed(self):
        a = analyze(frame([200.0, -100.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertFalse(analyze(frame([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
