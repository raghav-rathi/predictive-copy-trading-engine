"""Synthetic tests for winner_block_bootstrap. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_block_bootstrap.block_bootstrap import (
    analyze, block_bootstrap_means, bootstrap_stats)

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


class TestBlockBootstrap(unittest.TestCase):
    def test_iid_data_block_width_approx_iid_width(self):
        rng = np.random.default_rng(11)
        s = bootstrap_stats(rng.normal(10.0, 100.0, 400), seed=72)
        for L in ("5", "10", "20"):
            ratio = s["blocks"][L]["width_ratio_vs_iid"]
            self.assertGreater(ratio, 0.7, L)
            self.assertLess(ratio, 1.4, L)

    def test_ar1_block_ci_wider_than_iid(self):
        # phi=0.7 dependence: block resampling must widen the CI
        # materially vs the iid (L=1) bootstrap.
        s = bootstrap_stats(ar1(0.7, 600, seed=3), seed=72)
        self.assertGreater(s["blocks"]["10"]["width_ratio_vs_iid"], 1.3)
        self.assertGreater(s["blocks"]["10"]["bootstrap_se_usd"],
                           s["blocks"]["1"]["bootstrap_se_usd"])

    def test_deterministic_seed(self):
        x = ar1(0.5, 200, seed=1)
        a = block_bootstrap_means(x, 10, 500, seed=72)
        b = block_bootstrap_means(x, 10, 500, seed=72)
        c = block_bootstrap_means(x, 10, 500, seed=73)
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(np.array_equal(a, c))

    def test_block_covering_series_gives_sample_mean(self):
        x = np.arange(1.0, 51.0)
        means = block_bootstrap_means(x, 50, 100, seed=72)
        self.assertTrue(np.allclose(means, x.mean()))

    def test_strong_positive_mean_passes_gate(self):
        rng = np.random.default_rng(7)
        a = analyze(frame(list(rng.normal(30.0, 100.0, 400))))
        self.assertGreater(a["gate"]["pooled_ci95_lo_usd"], 0.0)
        self.assertTrue(a["gate"]["passes"])

    def test_zero_mean_fails_gate(self):
        a = analyze(frame(list(ar1(0.5, 400, seed=9))))
        self.assertLess(a["gate"]["pooled_ci95_lo_usd"], 0.0)
        self.assertFalse(a["gate"]["passes"])

    def test_exit_order_sorting_and_split(self):
        rng = np.random.default_rng(2)
        pnls = list(rng.normal(20.0, 100.0, 120))
        df = frame(pnls, ["day_of_week_effect", "hammer"] * 60)
        shuffled = df.sample(frac=1.0, random_state=1).reset_index(drop=True)
        a, b = analyze(df), analyze(shuffled)
        self.assertAlmostEqual(a["gate"]["pooled_ci95_lo_usd"],
                               b["gate"]["pooled_ci95_lo_usd"])
        self.assertEqual(a["by_underlying"]["hammer"]["trades"], 60)
        self.assertEqual(set(a["pooled"]["blocks"]), {"1", "5", "10", "20"})

    def test_too_few_fails_closed_and_empty(self):
        a = analyze(frame([10.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertFalse(analyze(frame([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
