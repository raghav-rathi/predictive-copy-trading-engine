"""Synthetic tests for winner_effective_bets. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_effective_bets.effective_bets import (
    analyze, cluster_stats, cluster_trades)

H = 3_600_000
START = 1773525600000


def frame(pnls, entry_hours):
    return pd.DataFrame({
        "net_pnl": pnls, "gross_pnl": pnls,
        "fees_usd": [0.0] * len(pnls),
        "entry_t": [START + int(h * H) for h in entry_hours],
        "exit_t": [START + int(h * H) + H for h in entry_hours],
        "coin": ["BTC"] * len(pnls)})


class TestClustering(unittest.TestCase):
    def test_chain_linkage(self):
        # Entries 0,5,10h chain into one cluster at 6h linkage
        # even though 0 and 10 are 10h apart (single-linkage).
        df = frame([1, 1, 1, 1], [0, 5, 10, 100])
        clusters = cluster_trades(df, 6.0)
        self.assertEqual([len(c) for c in clusters], [3, 1])

    def test_exactly_at_linkage_joins(self):
        df = frame([1, 1], [0, 6])
        self.assertEqual(len(cluster_trades(df, 6.0)), 1)
        df = frame([1, 1], [0, 7])
        self.assertEqual(len(cluster_trades(df, 6.0)), 2)

    def test_unsorted_input(self):
        df = frame([1, 1, 1], [100, 0, 5])
        self.assertEqual([len(c) for c in cluster_trades(df, 6.0)],
                         [2, 1])

    def test_empty(self):
        self.assertEqual(cluster_trades(frame([], []), 6.0), [])


class TestStats(unittest.TestCase):
    def test_effective_bets_equal_clusters(self):
        # 4 singleton clusters, equal |net| -> EB = 4.
        df = frame([100.0, -100.0, 100.0, -100.0],
                   [0, 100, 200, 300])
        s = cluster_stats(df, 6.0)
        self.assertEqual(s["clusters"], 4)
        self.assertAlmostEqual(s["effective_bets"], 4.0)
        self.assertAlmostEqual(s["cluster_win_rate"], 0.5)
        self.assertAlmostEqual(s["cluster_expectancy_usd"], 0.0)

    def test_effective_bets_dominant_cluster(self):
        # One cluster holds all |net| -> EB = 1.
        df = frame([1000.0, 0.0, 0.0], [0, 100, 200])
        s = cluster_stats(df, 6.0)
        self.assertAlmostEqual(s["effective_bets"], 1.0)
        self.assertAlmostEqual(
            s["largest_cluster_by_abs_net"]["signed_share_of_pooled_net"],
            1.0)

    def test_histogram_and_singletons(self):
        df = frame([1, 1, 1, 1, 1], [0, 1, 2, 100, 200])
        s = cluster_stats(df, 6.0)
        self.assertEqual(s["trades_per_cluster"]
                         ["histogram_size_to_clusters"],
                         {"1": 2, "3": 1})
        self.assertEqual(s["trades_per_cluster"]["singletons"], 2)
        self.assertEqual(s["trades_per_cluster"]["max"], 3)


class TestAnalyze(unittest.TestCase):
    def test_spread_entries_pass(self):
        df = frame([10.0] * 40, [i * 100 for i in range(40)])
        a = analyze(df)
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertEqual(a["headline_6h"]["clusters"], 40)
        self.assertIn("1h", a["sensitivity"])
        self.assertIn("24h", a["sensitivity"])

    def test_bunched_entries_fail(self):
        df = frame([10.0] * 40, [i * 1 for i in range(40)])
        a = analyze(df)
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["headline_6h"]["clusters"], 1)

    def test_linkage_sensitivity_monotone(self):
        df = frame([10.0] * 40, [i * 12 for i in range(40)])
        a = analyze(df)
        self.assertGreaterEqual(a["sensitivity"]["1h"]["clusters"],
                                a["headline_6h"]["clusters"])
        self.assertGreaterEqual(a["headline_6h"]["clusters"],
                                a["sensitivity"]["24h"]["clusters"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([10.0] * 5, [i * 100 for i in range(5)]))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")


if __name__ == "__main__":
    unittest.main()
