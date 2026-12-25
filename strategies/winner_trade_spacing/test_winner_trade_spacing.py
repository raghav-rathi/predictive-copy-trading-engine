"""Synthetic tests for winner_trade_spacing. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_trade_spacing.trade_spacing import (
    analyze, gaps_hours, spacing_stats)

H = 3_600_000
START = 1773525600000


def frame(entry_offsets_h, underlying=None):
    n = len(entry_offsets_h)
    df = pd.DataFrame({"net_pnl": [10.0] * n, "gross_pnl": [10.0] * n,
                       "fees_usd": [0.0] * n,
                       "entry_t": [START + int(o * H)
                                   for o in entry_offsets_h],
                       "exit_t": [START + int((o + 1) * H)
                                  for o in entry_offsets_h],
                       "coin": ["BTC"] * n})
    if underlying:
        df["underlying"] = underlying
    return df


class TestSpacingPrimitives(unittest.TestCase):
    def test_regular_spacing_cv_zero(self):
        s = spacing_stats([START + i * 24 * H for i in range(50)])
        self.assertAlmostEqual(s["mean_hours"], 24.0)
        self.assertAlmostEqual(s["median_hours"], 24.0)
        self.assertAlmostEqual(s["cv"], 0.0)
        self.assertAlmostEqual(s["burstiness"], -1.0)
        self.assertEqual(s["share_gap_lt_1h"], 0.0)
        self.assertEqual(s["share_gap_gt_7d"], 0.0)

    def test_gaps_sorted_input(self):
        g = gaps_hours([START + 10 * H, START, START + 4 * H])
        self.assertEqual(g.tolist(), [4.0, 6.0])

    def test_poisson_cv_near_one(self):
        rng = np.random.default_rng(11)
        gaps = rng.exponential(24.0, 4000)
        entries = START + np.cumsum(gaps) * H
        s = spacing_stats(entries)
        self.assertAlmostEqual(s["cv"], 1.0, delta=0.08)
        self.assertAlmostEqual(s["burstiness"], 0.0, delta=0.05)

    def test_bursty_cv_above_one(self):
        # Clusters of 10 simultaneous entries, 30d apart.
        entries = []
        for c in range(10):
            entries += [START + c * 30 * 24 * H] * 10
        s = spacing_stats(entries)
        self.assertGreater(s["cv"], 1.2)
        self.assertGreater(s["burstiness"], 0.0)
        self.assertAlmostEqual(s["share_gap_lt_1h"], 90 / 99)

    def test_long_gap_share(self):
        s = spacing_stats([START, START + 8 * 24 * H,
                           START + 9 * 24 * H])
        self.assertAlmostEqual(s["share_gap_gt_7d"], 0.5)

    def test_empty_and_single(self):
        self.assertEqual(spacing_stats([])["gaps"], 0)
        self.assertIsNone(spacing_stats([START])["cv"])


class TestAnalyze(unittest.TestCase):
    def test_regular_book_passes(self):
        a = analyze(frame([i * 24 for i in range(60)]))
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_bursty_book_fails(self):
        offsets = []
        for c in range(6):
            offsets += [c * 30 * 24] * 10
        a = analyze(frame(offsets))
        self.assertFalse(a["gate"]["passes"])
        self.assertGreater(a["gate"]["pooled_cv"], 1.2)

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([i * 24 for i in range(10)]))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_by_underlying_split(self):
        offsets = [i * 12 for i in range(40)]
        a = analyze(frame(offsets,
                          underlying=["dow", "hammer"] * 20))
        self.assertEqual(set(a["by_underlying"]), {"dow", "hammer"})
        self.assertEqual(a["by_underlying"]["dow"]["entries"], 20)
        # Each underlying alone is perfectly regular (24h gaps).
        self.assertAlmostEqual(a["by_underlying"]["dow"]["cv"], 0.0)


if __name__ == "__main__":
    unittest.main()
