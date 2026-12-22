"""Synthetic tests for winner_winsorization. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_winsorization.winsorization import (
    analyze, book_stats, trim, winsorize)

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


class TestBookStats(unittest.TestCase):
    def test_known_values(self):
        s = book_stats(np.array([100.0, -50.0, 50.0, -25.0]))
        self.assertEqual(s["trades"], 4)
        self.assertAlmostEqual(s["net_pnl_usd"], 75.0)
        self.assertAlmostEqual(s["expectancy_usd"], 18.75)
        self.assertAlmostEqual(s["profit_factor"], 2.0)
        self.assertAlmostEqual(s["win_rate"], 0.5)

    def test_no_losses_pf_none_and_empty(self):
        self.assertIsNone(book_stats(np.array([10.0, 20.0]))
                          ["profit_factor"])
        s = book_stats(np.array([]))
        self.assertEqual((s["trades"], s["expectancy_usd"]), (0, 0.0))


class TestWinsorizeTrim(unittest.TestCase):
    def test_clip_bounds_and_counts(self):
        x = np.arange(101.0)  # 0..100; 5th pct=5, 95th=95 exactly
        w = winsorize(x, 5.0, 95.0)
        self.assertEqual((w["lo_bound_usd"], w["hi_bound_usd"]), (5.0, 95.0))
        self.assertEqual((w["clipped_low"], w["clipped_high"]), (5, 5))
        self.assertEqual(w["trades"], 101)  # clip keeps every trade
        self.assertAlmostEqual(w["expectancy_usd"], 50.0)

    def test_trim_drops_tails(self):
        x = np.arange(101.0)
        t = trim(x, 5.0, 95.0)
        self.assertEqual((t["dropped_low"], t["dropped_high"]), (5, 5))
        self.assertEqual(t["trades"], 91)
        self.assertAlmostEqual(t["expectancy_usd"], 50.0)

    def test_winsorize_tames_single_outlier(self):
        x = np.concatenate([np.full(99, 10.0), [100000.0]])
        raw = book_stats(x)
        w = winsorize(x, 5.0, 95.0)
        self.assertGreater(raw["expectancy_usd"], 1000.0)
        self.assertAlmostEqual(w["expectancy_usd"], 10.0)
        self.assertEqual(w["clipped_high"], 1)

    def test_empty_winsorize_trim(self):
        self.assertIsNone(winsorize(np.array([]), 5, 95)["lo_bound_usd"])
        self.assertEqual(trim(np.array([]), 5, 95)["trades"], 0)


class TestAnalyze(unittest.TestCase):
    def test_broad_edge_passes_gate(self):
        rng = np.random.default_rng(1)
        a = analyze(frame(list(rng.normal(30.0, 100.0, 400))))
        self.assertGreater(a["gate"]["winsorized_5_95_expectancy_usd"], 0)
        self.assertGreaterEqual(
            a["gate"]["winsorized_5_95_profit_factor"], 1.10)
        self.assertTrue(a["gate"]["passes"])

    def test_tail_carried_edge_fails_gate(self):
        # 95 small losers + 5 huge wins: raw expectancy positive,
        # 5% winsorization clips the wins down to ~the loser level.
        pnls = [-10.0] * 95 + [1000.0] * 5
        a = analyze(frame(pnls))
        self.assertGreater(a["pooled"]["raw"]["expectancy_usd"], 0)
        self.assertLess(a["gate"]["winsorized_5_95_expectancy_usd"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_underlying_split_and_levels_present(self):
        rng = np.random.default_rng(2)
        pnls = list(rng.normal(20.0, 100.0, 200))
        a = analyze(frame(pnls, ["day_of_week_effect", "hammer"] * 100))
        for slug in ("day_of_week_effect", "hammer"):
            b = a["by_underlying"][slug]
            self.assertEqual(b["raw"]["trades"], 100)
            for tag in ("1_99", "5_95"):
                self.assertIn(f"winsorized_{tag}", b)
                self.assertIn(f"trimmed_{tag}", b)
                self.assertLessEqual(b[f"trimmed_{tag}"]["trades"], 100)

    def test_too_few_fails_closed_and_empty(self):
        a = analyze(frame([100.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertFalse(analyze(frame([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
