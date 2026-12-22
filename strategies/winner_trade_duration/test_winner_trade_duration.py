"""Synthetic tests for winner_trade_duration. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_trade_duration.trade_duration import (
    analyze, bucket_stats, dist_stats, duration_hours, pearson, spearman)

H = 3_600_000
START = 1773525600000


def frame(durations_h, pnls, underlying=None, coin=None, side=None):
    n = len(pnls)
    df = pd.DataFrame({
        "net_pnl": pnls, "gross_pnl": pnls, "fees_usd": [0.0] * n,
        "entry_t": [START + i * H for i in range(n)],
        "exit_t": [START + i * H + int(d * H)
                   for i, d in enumerate(durations_h)],
        "coin": coin or ["BTC"] * n, "side": side or ["long"] * n})
    if underlying:
        df["underlying"] = underlying
    return df


class TestTradeDuration(unittest.TestCase):
    def test_duration_hours(self):
        df = frame([1.5, 24.0], [10.0, -5.0])
        self.assertEqual(list(duration_hours(df)), [1.5, 24.0])
        self.assertEqual(len(duration_hours(frame([], []))), 0)

    def test_dist_stats(self):
        s = dist_stats(np.arange(1.0, 101.0))
        self.assertEqual(s["trades"], 100)
        self.assertAlmostEqual(s["mean_h"], 50.5)
        self.assertAlmostEqual(s["median_h"], 50.5)
        self.assertAlmostEqual(s["p10_h"], 10.9)
        self.assertAlmostEqual(s["p90_h"], 90.1)
        self.assertEqual(s["max_h"], 100.0)
        self.assertEqual(dist_stats(np.array([]))["trades"], 0)

    def test_pearson_perfect_and_zero_variance(self):
        x = np.arange(10.0)
        self.assertAlmostEqual(pearson(x, 2 * x + 1), 1.0)
        self.assertAlmostEqual(pearson(x, -x), -1.0)
        self.assertEqual(pearson(np.ones(5), x[:5]), 0.0)
        self.assertEqual(pearson(np.array([1.0]), np.array([2.0])), 0.0)

    def test_spearman_monotone_nonlinear_and_ties(self):
        x = np.arange(1.0, 21.0)
        self.assertAlmostEqual(spearman(x, x ** 3), 1.0)
        self.assertLess(pearson(x, x ** 3), 1.0)
        # Tied durations share average ranks; still perfectly monotone.
        self.assertAlmostEqual(
            spearman(np.array([1., 1., 2., 2., 3.]),
                     np.array([5., 5., 9., 9., 20.])), 1.0)

    def test_buckets_partition_and_edges(self):
        dur = np.array([4.0, 4.5, 12.0, 24.0, 72.0, 100.0])
        pnl = np.array([10., 20., -30., 40., -50., 60.])
        b = bucket_stats(dur, pnl)
        self.assertEqual([b[k]["trades"] for k in
                          ("<=4h", "4-12h", "12-24h", "24-72h", ">72h")],
                         [1, 2, 1, 1, 1])  # upper edge inclusive
        self.assertAlmostEqual(b["4-12h"]["expectancy_usd"], -5.0)
        self.assertAlmostEqual(sum(v["net_pnl_usd"] for v in b.values()),
                               pnl.sum())

    def test_uncorrelated_passes_gate(self):
        rng = np.random.default_rng(4)
        dur = rng.uniform(1, 100, 400)
        pnl = rng.normal(25.0, 100.0, 400)
        a = analyze(frame(list(dur), list(pnl)))
        self.assertLess(abs(a["gate"]["pooled_pearson_duration_net"]), 0.2)
        self.assertTrue(a["gate"]["passes"])

    def test_duration_driven_pnl_fails_gate(self):
        rng = np.random.default_rng(4)
        dur = rng.uniform(1, 100, 400)
        pnl = 3.0 * dur + rng.normal(0.0, 20.0, 400)
        a = analyze(frame(list(dur), list(pnl)))
        self.assertGreater(a["gate"]["pooled_pearson_duration_net"], 0.2)
        self.assertFalse(a["gate"]["passes"])

    def test_group_splits(self):
        n = 60
        df = frame([10.0] * n, [10.0] * n,
                   underlying=["day_of_week_effect", "hammer"] * 30,
                   coin=["BTC", "ETH", "HYPE"] * 20,
                   side=["long", "short"] * 30)
        a = analyze(df)
        self.assertEqual(a["by_underlying"]["hammer"]["trades"], 30)
        self.assertEqual(a["by_coin"]["HYPE"]["trades"], 20)
        self.assertEqual(a["by_side"]["short"]["trades"], 30)
        self.assertEqual(a["by_side"]["long"]["mean_h"], 10.0)

    def test_too_few_fails_closed_and_empty(self):
        a = analyze(frame([10.0] * 10, [5.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertFalse(analyze(frame([], []))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
