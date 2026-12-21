"""Synthetic tests for winner_trade_clustering. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_trade_clustering.clustering import (
    analyze, burstiness, daily_stats, gap_stats)

H = 3_600_000
D = 86_400_000
# 2026-03-16T00:00:00Z, a UTC midnight.
START = 1773619200000


def frame(exit_offsets_ms, pnls, underlying=None):
    n = len(pnls)
    df = pd.DataFrame({"net_pnl": pnls, "gross_pnl": pnls,
                       "fees_usd": [0.0] * n,
                       "entry_t": [START + o - H for o in exit_offsets_ms],
                       "exit_t": [START + o for o in exit_offsets_ms],
                       "coin": ["BTC"] * n})
    if underlying:
        df["underlying"] = underlying
    return df


class TestClustering(unittest.TestCase):
    def test_even_daily_trades_pass_gate(self):
        # 1 trade/day for 100 days, +$10 each: top decile = 10
        # days = 10% of net; gaps all exactly 24h.
        a = analyze(frame([i * D for i in range(100)], [10.0] * 100))
        self.assertTrue(a["gate"]["passes"])
        self.assertAlmostEqual(
            a["pooled"]["daily"]["top_decile_days"]["share_of_net_pnl"], 0.10)
        g = a["pooled"]["gaps"]
        self.assertEqual(g["median_hours"], 24.0)
        self.assertEqual(g["share_within_24h"], 1.0)
        self.assertEqual(g["share_within_6h"], 0.0)
        # Perfectly regular daily counts -> B = -1.
        self.assertAlmostEqual(
            a["pooled"]["daily"]["burstiness_calendar_days"], -1.0)

    def test_burst_days_carry_net_fails_gate(self):
        # 90 quiet days (+$1, 1 trade) + 10 burst days (10 trades
        # of +$10): top decile by count = burst days = 1000/1090.
        offsets, pnls = [], []
        for i in range(90):
            offsets.append(i * D)
            pnls.append(1.0)
        for i in range(90, 100):
            for j in range(10):
                offsets.append(i * D + j * H)
                pnls.append(10.0)
        a = analyze(frame(offsets, pnls))
        self.assertFalse(a["gate"]["passes"])
        td = a["pooled"]["daily"]["top_decile_days"]
        self.assertEqual(td["days"], 10)
        self.assertAlmostEqual(td["share_of_net_pnl"], 1000.0 / 1090.0)
        self.assertEqual(
            a["pooled"]["daily"]["trades_per_active_day"]["max"], 10)
        self.assertGreater(
            a["pooled"]["daily"]["burstiness_calendar_days"], 0.0)

    def test_gap_shares_and_percentiles(self):
        # Exits at 0h, 1h, 7h, 31h -> gaps 1, 6, 24 hours.
        g = gap_stats([START, START + H, START + 7 * H, START + 31 * H])
        self.assertEqual(g["gaps"], 3)
        self.assertEqual(g["median_hours"], 6.0)
        self.assertAlmostEqual(g["share_within_1h"], 1 / 3)
        self.assertAlmostEqual(g["share_within_6h"], 2 / 3)
        self.assertEqual(g["share_within_24h"], 1.0)

    def test_burstiness_bounds(self):
        self.assertAlmostEqual(burstiness([2, 2, 2, 2]), -1.0)
        # mean 10, std 17.32 -> B = 7.32/27.32 = 0.268.
        self.assertAlmostEqual(burstiness([0, 0, 0, 40]), 0.2679, places=3)
        self.assertGreater(burstiness([0] * 99 + [100]), 0.5)
        self.assertEqual(burstiness([]), 0.0)
        self.assertEqual(burstiness([0, 0]), 0.0)

    def test_daily_histogram_and_zero_days(self):
        # Days 0 (2 trades), 2 (1 trade): calendar span 3 days.
        d = daily_stats([START, START + H, START + 2 * D],
                        [5.0, 5.0, -2.0])
        self.assertEqual(d["active_days"], 2)
        self.assertEqual(d["calendar_days"], 3)
        self.assertEqual(d["count_histogram"], {"1": 1, "2": 1})
        self.assertAlmostEqual(d["total_net_pnl_usd"], 8.0)

    def test_split_sorting_and_fails_closed(self):
        offsets = [i * D for i in range(60)]
        df = frame(offsets, [10.0] * 60,
                   ["day_of_week_effect", "hammer"] * 30)
        shuffled = df.sample(frac=1.0, random_state=1).reset_index(drop=True)
        a, b = analyze(df), analyze(shuffled)
        self.assertEqual(a["pooled"]["gaps"], b["pooled"]["gaps"])
        self.assertEqual(a["by_underlying"]["hammer"]["trades"], 30)
        few = analyze(frame([i * D for i in range(10)], [10.0] * 10))
        self.assertFalse(few["gate"]["passes"])
        self.assertIn("reason", few["gate"])
        losing = analyze(frame([i * D for i in range(60)], [-10.0] * 60))
        self.assertFalse(losing["gate"]["passes"])
        self.assertFalse(analyze(frame([], []))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
