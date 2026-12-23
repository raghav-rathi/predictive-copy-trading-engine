"""Synthetic tests for winner_gini_concentration. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_gini_concentration.gini_concentration import (
    analyze, concentration_stats, effective_count, gini, top_decile_share)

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


class TestGiniPrimitives(unittest.TestCase):
    def test_equal_values_zero_gini_full_effective(self):
        x = np.full(50, 20.0)
        self.assertAlmostEqual(gini(x), 0.0)
        self.assertAlmostEqual(effective_count(x), 50.0)
        share, k = top_decile_share(x)
        self.assertEqual(k, 5)
        self.assertAlmostEqual(share, 0.10)

    def test_known_gini_and_effective(self):
        self.assertAlmostEqual(gini(np.array([1.0, 3.0])), 0.25)
        self.assertAlmostEqual(effective_count(np.array([1.0, 3.0])), 1.6)

    def test_single_and_empty(self):
        self.assertEqual(gini(np.array([42.0])), 0.0)
        self.assertAlmostEqual(effective_count(np.array([42.0])), 1.0)
        self.assertIsNone(gini(np.array([])))
        self.assertEqual(effective_count(np.array([])), 0.0)
        self.assertEqual(top_decile_share(np.array([])), (None, 0))

    def test_one_takes_all(self):
        x = np.concatenate([np.full(99, 1.0), [100000.0]])
        self.assertGreater(gini(x), 0.95)
        self.assertLess(effective_count(x), 1.01)
        share, k = top_decile_share(x)
        self.assertEqual(k, 10)
        self.assertGreater(share, 0.99)

    def test_top_decile_known_share(self):
        share, k = top_decile_share(np.arange(1.0, 101.0))
        self.assertEqual(k, 10)
        self.assertAlmostEqual(share, 955.0 / 5050.0)


class TestConcentrationStats(unittest.TestCase):
    def test_known_values(self):
        s = concentration_stats(np.array([100.0, -50.0, 50.0, -25.0]))
        self.assertEqual((s["win_trades"], s["loss_trades"]), (2, 2))
        self.assertAlmostEqual(s["gross_wins_usd"], 150.0)
        self.assertAlmostEqual(s["gross_losses_usd"], 75.0)
        self.assertAlmostEqual(s["profit_factor"], 2.0)
        self.assertAlmostEqual(s["win_gini"], 500.0 / 300.0 - 1.5)
        self.assertAlmostEqual(s["effective_wins"], 1.8)
        self.assertEqual(s["top_decile_wins_count"], 1)
        self.assertAlmostEqual(s["top_decile_wins_share"], 100.0 / 150.0)

    def test_no_wins_and_empty(self):
        s = concentration_stats(np.array([-10.0, -20.0]))
        self.assertIsNone(s["win_gini"])
        self.assertEqual(s["effective_wins"], 0.0)
        self.assertIsNone(s["top_decile_wins_share"])
        e = concentration_stats(np.array([]))
        self.assertEqual(e["trades"], 0)
        self.assertIsNone(e["loss_gini"])


class TestAnalyze(unittest.TestCase):
    def test_broad_wins_pass_gate(self):
        rng = np.random.default_rng(1)
        a = analyze(frame(list(rng.normal(30.0, 100.0, 400))))
        self.assertLessEqual(a["gate"]["win_gini"], 0.65)
        self.assertGreaterEqual(a["gate"]["effective_wins"], 40.0)
        self.assertTrue(a["gate"]["passes"])

    def test_concentrated_wins_fail_gate(self):
        pnls = [1.0] * 95 + [1000.0] * 5 + [-10.0] * 50
        a = analyze(frame(pnls))
        self.assertGreater(a["pooled"]["net_pnl_usd"], 0)
        self.assertLess(a["gate"]["effective_wins"], 40.0)
        self.assertFalse(a["gate"]["passes"])

    def test_underlying_split_present(self):
        rng = np.random.default_rng(2)
        pnls = list(rng.normal(20.0, 100.0, 200))
        a = analyze(frame(pnls, ["day_of_week_effect", "hammer"] * 100))
        for slug in ("day_of_week_effect", "hammer"):
            b = a["by_underlying"][slug]
            self.assertEqual(b["trades"], 100)
            self.assertIsNotNone(b["win_gini"])
            self.assertGreater(b["effective_wins"], 0)

    def test_too_few_fails_closed_and_empty(self):
        a = analyze(frame([100.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertFalse(analyze(frame([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
