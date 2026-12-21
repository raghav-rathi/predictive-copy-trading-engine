"""Synthetic tests for winner_newey_west_significance. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_newey_west_significance.newey_west import (
    analyze, auto_bandwidth, daily_series, hac_stats, long_run_variance)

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


def ar1(phi, n, seed, mean=0.0):
    rng = np.random.default_rng(seed)
    e = rng.normal(0.0, 1.0, n)
    x = np.zeros(n)
    for i in range(1, n):
        x[i] = phi * x[i - 1] + e[i]
    return mean + 100.0 * x


class TestNeweyWest(unittest.TestCase):
    def test_auto_bandwidth_rule(self):
        self.assertEqual(auto_bandwidth(100), 4)
        self.assertEqual(auto_bandwidth(358), 5)
        self.assertEqual(auto_bandwidth(0), 0)

    def test_ar1_inflates_hac_se_vs_iid(self):
        # phi=0.6: true LRV/gamma0 = (1+phi)/(1-phi) = 4, so the
        # HAC SE should be well above the iid SE even with the
        # Bartlett truncation at the auto bandwidth.
        s = hac_stats(ar1(0.6, 2000, seed=3))
        self.assertGreater(s["hac"]["auto"]["se_usd"],
                           1.3 * s["iid"]["se_usd"])
        self.assertGreater(s["hac"]["lag10"]["variance_ratio_vs_iid"], 2.0)
        self.assertLess(s["hac"]["auto"]["effective_n"], 0.6 * 2000)

    def test_white_noise_hac_se_near_iid(self):
        rng = np.random.default_rng(11)
        s = hac_stats(rng.normal(0.0, 100.0, 2000))
        ratio = s["hac"]["auto"]["se_usd"] / s["iid"]["se_usd"]
        self.assertGreater(ratio, 0.75)
        self.assertLess(ratio, 1.3)

    def test_lrv_bandwidth_zero_is_variance(self):
        rng = np.random.default_rng(5)
        x = rng.normal(10.0, 50.0, 300)
        self.assertAlmostEqual(long_run_variance(x, 0),
                               float(x.var(ddof=0)), places=6)

    def test_strong_positive_mean_passes_gate(self):
        rng = np.random.default_rng(7)
        a = analyze(frame(list(rng.normal(30.0, 100.0, 400))))
        self.assertGreater(a["gate"]["pooled_hac_t_auto"], 2.0)
        self.assertTrue(a["gate"]["passes"])

    def test_zero_mean_fails_gate(self):
        a = analyze(frame(list(ar1(0.5, 400, seed=9))))
        self.assertFalse(a["gate"]["passes"])

    def test_daily_aggregation_with_zero_days(self):
        # Exits on day 0 (twice) and day 2: day 1 is a zero day.
        df = pd.DataFrame({
            "net_pnl": [10.0, 5.0, -3.0],
            "exit_t": [START, START + H, START + 2 * 86_400_000]})
        self.assertEqual(list(daily_series(df)), [15.0, 0.0, -3.0])

    def test_exit_order_sorting_and_split(self):
        rng = np.random.default_rng(2)
        pnls = list(rng.normal(20.0, 100.0, 120))
        df = frame(pnls, ["day_of_week_effect", "hammer"] * 60)
        shuffled = df.sample(frac=1.0, random_state=1).reset_index(drop=True)
        a, b = analyze(df), analyze(shuffled)
        self.assertAlmostEqual(a["gate"]["pooled_hac_t_auto"],
                               b["gate"]["pooled_hac_t_auto"])
        self.assertEqual(a["by_underlying"]["hammer"]["trades"], 60)
        self.assertEqual(set(a["pooled"]["hac"]), {"auto", "lag5", "lag10"})

    def test_too_few_fails_closed_and_empty(self):
        a = analyze(frame([10.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertFalse(analyze(frame([]))["gate"]["passes"])
        self.assertEqual(hac_stats(np.ones(50))["iid"]["t"], 0.0)


if __name__ == "__main__":
    unittest.main()
