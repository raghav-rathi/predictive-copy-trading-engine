"""Synthetic tests for winner_intramonth_profile. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_intramonth_profile.intramonth_profile import (
    analyze, bucket_stats, tercile_of_month, week_of_month)

DAY = 86_400_000
# 2026-04-01 00:00 UTC
APR1 = int(pd.Timestamp("2026-04-01", tz="UTC").timestamp() * 1000)


def frame(days_pnls, underlying=None):
    days = [d for d, _ in days_pnls]
    pnls = [p for _, p in days_pnls]
    n = len(pnls)
    df = pd.DataFrame({"net_pnl": pnls, "gross_pnl": pnls,
                       "fees_usd": [0.0] * n,
                       "entry_t": [APR1 + (d - 1) * DAY for d in days],
                       "exit_t": [APR1 + d * DAY for d in days],
                       "coin": ["BTC"] * n})
    if underlying:
        df["underlying"] = underlying
    return df


class TestBuckets(unittest.TestCase):
    def test_week_boundaries(self):
        self.assertEqual([week_of_month(d) for d in (1, 7, 8, 14, 15, 21,
                                                     22, 28, 29, 31)],
                         [1, 1, 2, 2, 3, 3, 4, 4, 5, 5])

    def test_tercile_boundaries(self):
        self.assertEqual([tercile_of_month(d) for d in (1, 10, 11, 20,
                                                        21, 31)],
                         [0, 0, 1, 1, 2, 2])

    def test_invalid_day(self):
        with self.assertRaises(ValueError):
            week_of_month(0)
        with self.assertRaises(ValueError):
            tercile_of_month(32)

    def test_bucket_stats_share(self):
        b = bucket_stats(np.array([30.0, -10.0]), 40.0)
        self.assertEqual(b["trades"], 2)
        self.assertAlmostEqual(b["net_pnl_usd"], 20.0)
        self.assertAlmostEqual(b["share_of_net"], 0.5)
        self.assertIsNone(bucket_stats(np.array([1.0]), -5.0)["share_of_net"])


class TestAnalyze(unittest.TestCase):
    def test_even_book_passes(self):
        # 8 trades of +$10 in each week bucket -> each share 0.2.
        rows = []
        for d in (3, 10, 17, 24, 30):
            rows += [(d, 10.0)] * 8
        a = analyze(frame(rows))
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertEqual(a["positive_weeks"], 5)
        self.assertAlmostEqual(a["max_week_share_of_net"], 0.2)

    def test_concentrated_book_fails(self):
        rows = [(3, 100.0)] * 30 + [(10, 1.0)] * 10
        a = analyze(frame(rows))
        self.assertFalse(a["gate"]["passes"])
        self.assertGreater(a["max_week_share_of_net"], 0.5)
        self.assertEqual(a["max_week"], "1-7")

    def test_few_positive_weeks_fails(self):
        rows = ([(3, 10.0)] * 10 + [(10, 10.0)] * 10
                + [(17, -5.0)] * 10 + [(24, -5.0)] * 10)
        a = analyze(frame(rows))
        self.assertEqual(a["positive_weeks"], 2)
        self.assertFalse(a["gate"]["passes"])

    def test_buckets_partition_book(self):
        rows = [(d, float(d)) for d in range(1, 31)]
        a = analyze(frame(rows))
        for prof in (a["by_week_of_month"], a["by_tercile"]):
            self.assertEqual(sum(b["trades"] for b in prof.values()), 30)
            self.assertAlmostEqual(
                sum(b["net_pnl_usd"] for b in prof.values()),
                a["total_net_pnl_usd"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([(3, 100.0)] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_negative_book_fails_closed(self):
        a = analyze(frame([(3, -10.0)] * 40))
        self.assertFalse(a["gate"]["passes"])
        self.assertIsNone(a["max_week_share_of_net"])

    def test_by_underlying_split(self):
        rows = [(3, 10.0), (17, -5.0)] * 20
        a = analyze(frame(rows, underlying=["dow", "hammer"] * 20))
        self.assertEqual(set(a["by_underlying"]), {"dow", "hammer"})
        self.assertEqual(a["by_underlying"]["dow"]["trades"], 20)


if __name__ == "__main__":
    unittest.main()
