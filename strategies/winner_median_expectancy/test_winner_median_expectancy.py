"""Synthetic tests for winner_median_expectancy. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_median_expectancy.median_expectancy import (
    analyze, distribution_stats, interquartile_mean, trimmed_mean)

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


class TestDistributionStats(unittest.TestCase):
    def test_symmetric_known_values(self):
        s = distribution_stats(np.array([-30.0, -10.0, 10.0, 30.0]))
        self.assertEqual(s["trades"], 4)
        self.assertAlmostEqual(s["mean_usd"], 0.0)
        self.assertAlmostEqual(s["median_usd"], 0.0)
        self.assertAlmostEqual(s["q25_usd"], -15.0)
        self.assertAlmostEqual(s["q75_usd"], 15.0)
        self.assertAlmostEqual(s["interquartile_mean_usd"], 0.0)
        self.assertEqual(s["interquartile_trades"], 2)
        self.assertAlmostEqual(s["share_positive"], 0.5)
        self.assertAlmostEqual(s["share_above_mean"], 0.5)
        self.assertAlmostEqual(s["mean_median_gap_usd"], 0.0)

    def test_uniform_0_to_100(self):
        s = distribution_stats(np.arange(101.0))
        self.assertAlmostEqual(s["mean_usd"], 50.0)
        self.assertAlmostEqual(s["median_usd"], 50.0)
        self.assertEqual((s["q25_usd"], s["q75_usd"]), (25.0, 75.0))
        self.assertAlmostEqual(s["interquartile_mean_usd"], 50.0)
        self.assertEqual(s["interquartile_trades"], 51)
        self.assertAlmostEqual(s["trimmed_mean_10pct_usd"], 50.0)
        self.assertEqual(s["trimmed_trades"], 81)

    def test_skew_shares_and_gap(self):
        s = distribution_stats(np.array([0.0] * 9 + [100.0]))
        self.assertAlmostEqual(s["mean_usd"], 10.0)
        self.assertAlmostEqual(s["median_usd"], 0.0)
        self.assertAlmostEqual(s["mean_median_gap_usd"], 10.0)
        self.assertAlmostEqual(s["share_positive"], 0.1)
        self.assertAlmostEqual(s["share_above_mean"], 0.1)

    def test_outlier_does_not_move_centre(self):
        x = np.concatenate([np.full(99, 10.0), [100000.0]])
        s = distribution_stats(x)
        self.assertGreater(s["mean_usd"], 1000.0)
        self.assertAlmostEqual(s["median_usd"], 10.0)
        self.assertAlmostEqual(s["interquartile_mean_usd"], 10.0)
        self.assertAlmostEqual(s["trimmed_mean_10pct_usd"], 10.0)

    def test_empty(self):
        s = distribution_stats(np.array([]))
        self.assertEqual(s["trades"], 0)
        self.assertIsNone(s["median_usd"])
        self.assertIsNone(s["interquartile_mean_usd"])
        self.assertEqual(interquartile_mean(np.array([])), (None, 0))
        self.assertEqual(trimmed_mean(np.array([])), (None, 0))

    def test_trimmed_mean_drops_floor_frac_each_tail(self):
        tm, kept = trimmed_mean(np.arange(50.0))  # drop 5 + 5
        self.assertEqual(kept, 40)
        self.assertAlmostEqual(tm, 24.5)


class TestAnalyze(unittest.TestCase):
    def test_broad_positive_centre_passes_gate(self):
        rng = np.random.default_rng(1)
        a = analyze(frame(list(rng.normal(30.0, 100.0, 400))))
        self.assertGreater(a["gate"]["interquartile_mean_usd"], 0)
        self.assertGreaterEqual(a["gate"]["median_usd"], -25.0)
        self.assertTrue(a["gate"]["passes"])

    def test_negative_median_fails_gate_despite_positive_iqm(self):
        a = analyze(frame([-100.0] * 60 + [200.0] * 40))
        self.assertAlmostEqual(a["pooled"]["median_usd"], -100.0)
        self.assertGreater(a["pooled"]["mean_usd"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_negative_iqm_fails_gate_despite_ok_median(self):
        rng = np.random.default_rng(3)
        a = analyze(frame(list(rng.normal(-5.0, 10.0, 400))))
        self.assertGreaterEqual(a["gate"]["median_usd"], -25.0)
        self.assertLess(a["gate"]["interquartile_mean_usd"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_underlying_split_present(self):
        rng = np.random.default_rng(2)
        pnls = list(rng.normal(20.0, 100.0, 200))
        a = analyze(frame(pnls, ["day_of_week_effect", "hammer"] * 100))
        for slug in ("day_of_week_effect", "hammer"):
            b = a["by_underlying"][slug]
            self.assertEqual(b["trades"], 100)
            self.assertIsNotNone(b["median_usd"])
            self.assertIsNotNone(b["interquartile_mean_usd"])

    def test_too_few_fails_closed_and_empty(self):
        a = analyze(frame([100.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertFalse(analyze(frame([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
