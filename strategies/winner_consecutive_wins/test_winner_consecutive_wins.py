"""Synthetic tests for winner_consecutive_wins. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_consecutive_wins.consecutive_wins import (
    analyze, expected_longest_iid, find_win_streaks, win_streak_stats)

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


class TestFindStreaks(unittest.TestCase):
    def test_known_streaks_zero_breaks(self):
        s = find_win_streaks(np.array([10.0, 20.0, 0.0, 5.0, -1.0, 7.0]))
        self.assertEqual([x["length"] for x in s], [2, 1, 1])
        self.assertAlmostEqual(s[0]["pnl_usd"], 30.0)
        self.assertEqual((s[0]["start"], s[0]["end"]), (0, 1))

    def test_trailing_streak_and_none(self):
        self.assertEqual(find_win_streaks(np.array([-1.0, -2.0])), [])
        s = find_win_streaks(np.array([-1.0, 3.0, 4.0]))
        self.assertEqual((s[0]["length"], s[0]["end"]), (2, 2))


class TestStats(unittest.TestCase):
    def test_counts_and_top_share(self):
        pnl = np.array([10.0] * 5 + [-5.0] + [10.0] * 3 + [-5.0]
                       + [100.0] * 2)
        s = win_streak_stats(pnl, float(pnl.sum()), n_sims=200)
        self.assertEqual(s["longest_win_streak"], 5)
        self.assertAlmostEqual(s["longest_win_streak_pnl_usd"], 50.0)
        self.assertAlmostEqual(s["top_win_streak_pnl_usd"], 200.0)
        self.assertEqual(s["top_win_streak_length"], 2)
        self.assertEqual((s["win_streaks_ge3"], s["win_streaks_ge5"]), (2, 1))
        self.assertAlmostEqual(
            s["top_win_streak_share_of_pooled_net"], 200.0 / 270.0)

    def test_iid_expectation_sane_and_seeded(self):
        a = expected_longest_iid(360, 0.42, n_sims=2000)
        b = expected_longest_iid(360, 0.42, n_sims=2000)
        self.assertEqual(a, b)  # seeded: reproducible
        self.assertGreater(a["expected_longest"], 3.0)
        self.assertLess(a["expected_longest"], 10.0)
        self.assertGreaterEqual(a["p95_longest"], a["expected_longest"])
        self.assertEqual(expected_longest_iid(0, 0.5)["expected_longest"], 0.0)
        self.assertEqual(
            expected_longest_iid(50, 1.0)["expected_longest"], 50.0)


class TestAnalyze(unittest.TestCase):
    def test_long_streak_small_share_passes(self):
        # 8-win streak of $10, then alternating wins/losses netting
        # far more, so top streak share stays well under 25%.
        pnls = [10.0] * 8 + [-5.0] + [50.0, -10.0] * 20
        a = analyze(frame(pnls), n_sims=200)
        self.assertEqual(a["pooled"]["longest_win_streak"], 8)
        self.assertLessEqual(
            a["gate"]["top_win_streak_share_of_pooled_net"], 0.25)
        self.assertTrue(a["gate"]["passes"])

    def test_short_longest_streak_fails(self):
        pnls = [50.0, -10.0] * 25  # longest win streak 1
        a = analyze(frame(pnls), n_sims=200)
        self.assertEqual(a["pooled"]["longest_win_streak"], 1)
        self.assertFalse(a["gate"]["passes"])

    def test_top_streak_dominates_fails(self):
        pnls = [100.0] * 10 + [-40.0] * 20 + [10.0, -5.0] * 5
        a = analyze(frame(pnls), n_sims=200)
        self.assertGreaterEqual(a["pooled"]["longest_win_streak"], 8)
        self.assertGreater(
            a["gate"]["top_win_streak_share_of_pooled_net"], 0.25)
        self.assertFalse(a["gate"]["passes"])

    def test_exit_order_matters(self):
        pnls = [10.0] * 8 + [-5.0] * 30
        df = frame(pnls)
        shuffled = df.iloc[::-1].reset_index(drop=True)
        # exit_t travels with rows, so sorting restores streak
        a = analyze(shuffled, n_sims=200)
        self.assertEqual(a["pooled"]["longest_win_streak"], 8)

    def test_underlying_split(self):
        pnls = [10.0, -5.0] * 30
        a = analyze(frame(pnls, ["day_of_week_effect", "hammer"] * 30),
                    n_sims=200)
        for slug in ("day_of_week_effect", "hammer"):
            self.assertEqual(a["by_underlying"][slug]["trades"], 30)
        self.assertEqual(a["pooled"]["trades"], 60)

    def test_too_few_fails_closed_and_empty(self):
        a = analyze(frame([10.0] * 10), n_sims=200)
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertFalse(analyze(frame([]), n_sims=200)["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
