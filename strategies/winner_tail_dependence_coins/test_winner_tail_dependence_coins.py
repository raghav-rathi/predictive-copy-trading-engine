"""Synthetic tests for winner_tail_dependence_coins. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_tail_dependence_coins.tail_dependence import (
    analyze, daily_pnl_by_coin, tail_stats, worst_decile_threshold)
from strategies.winner_tail_dependence_coins import risk as R

DAY = 86_400_000
START = R.START_MS  # 2026-03-14 22:00 UTC
# 100-day synthetic window: touches 101 UTC calendar days, so use
# end = START + 99*DAY + 1h to land on exactly 100 days.
END_100 = START + 99 * DAY + 3_600_000


def frame(rows):
    """rows: (day_offset, coin, net_pnl), exiting midday UTC."""
    return pd.DataFrame(
        [{"net_pnl": pnl, "gross_pnl": pnl, "fees_usd": 0.0,
          "entry_t": START + d * DAY, "exit_t": START + d * DAY + 3_600_000,
          "coin": coin, "underlying": "day_of_week_effect"}
         for d, coin, pnl in rows])


def book(worst_days):
    """100 days x 3 coins; each coin loses -100 on its worst days,
    gains +10 otherwise. worst_days: {coin: set(day_offsets)}."""
    rows = []
    for coin, worst in worst_days.items():
        for d in range(100):
            rows.append((d, coin, -100.0 if d in worst else 10.0))
    return frame(rows)


class TestDailyByCoin(unittest.TestCase):
    def test_zero_filled_and_split(self):
        f = daily_pnl_by_coin(frame([(0, "BTC", 100.0), (2, "ETH", -40.0),
                                     (2, "BTC", 10.0)]))
        self.assertEqual(len(f), 287)  # 2026-03-14..2026-12-25
        self.assertEqual(list(f.columns), ["BTC", "ETH", "HYPE"])
        self.assertAlmostEqual(f["BTC"].iloc[0], 100.0)
        self.assertAlmostEqual(f["BTC"].iloc[2], 10.0)
        self.assertAlmostEqual(f["ETH"].iloc[2], -40.0)
        self.assertTrue((f["HYPE"] == 0).all())

    def test_empty_trades(self):
        f = daily_pnl_by_coin(pd.DataFrame(
            columns=["net_pnl", "exit_t", "coin"]))
        self.assertEqual(f.shape, (287, 3))
        self.assertTrue((f == 0).all().all())


class TestThreshold(unittest.TestCase):
    def test_known_quantile(self):
        x = np.arange(101.0)  # 0..100, 10th pct = 10
        self.assertAlmostEqual(worst_decile_threshold(x), 10.0)

    def test_worst_decile_marginal(self):
        trades = book({"BTC": set(range(10)), "ETH": set(range(10, 20)),
                       "HYPE": set(range(20, 30))})
        a = analyze(trades, START, END_100)
        self.assertEqual(a["days"], 100)
        for coin in ("BTC", "ETH", "HYPE"):
            self.assertEqual(a["per_coin"][coin]["worst_days"], 10)
            self.assertAlmostEqual(a["per_coin"][coin]["worst_rate"], 0.10)


class TestAnalyze(unittest.TestCase):
    def test_disjoint_tails_pass(self):
        trades = book({"BTC": set(range(10)), "ETH": set(range(10, 20)),
                       "HYPE": set(range(20, 30))})
        a = analyze(trades, START, END_100)
        self.assertEqual(a["max_joint_rate"], 0.0)
        self.assertEqual(a["max_tail_dependence_ratio"], 0.0)
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_cooccurring_tails_fail(self):
        trades = book({c: set(range(10)) for c in ("BTC", "ETH", "HYPE")})
        a = analyze(trades, START, END_100)
        self.assertAlmostEqual(a["max_joint_rate"], 0.10)
        self.assertAlmostEqual(a["max_tail_dependence_ratio"], 10.0)
        self.assertFalse(a["gate"]["passes"])

    def test_joint_rate_and_conditional(self):
        # BTC/ETH share 2 of their 10 worst days: joint 0.02 = gate bar.
        trades = book({"BTC": set(range(10)),
                       "ETH": set(range(8, 18)),
                       "HYPE": set(range(30, 40))})
        a = analyze(trades, START, END_100)
        pair = a["pairs"]["BTC-ETH"]
        self.assertEqual(pair["joint_days"], 2)
        self.assertAlmostEqual(pair["joint_rate"], 0.02)
        self.assertAlmostEqual(pair["tail_dependence_ratio"], 2.0)
        self.assertAlmostEqual(pair["conditional_rate_b_given_a"], 0.2)
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([(i, "BTC", 100.0) for i in range(10)]))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_tail_stats_pairs_complete(self):
        idx = pd.date_range("2026-01-01", periods=50, freq="D", tz="UTC")
        f = pd.DataFrame({"BTC": np.linspace(-50, 50, 50),
                          "ETH": np.linspace(50, -50, 50),
                          "HYPE": np.zeros(50)}, index=idx)
        s = tail_stats(f)
        self.assertEqual(set(s["pairs"]),
                         {"BTC-ETH", "BTC-HYPE", "ETH-HYPE"})
        # HYPE all-zero: threshold 0, every day is "worst" (tie mass).
        self.assertEqual(s["per_coin"]["HYPE"]["worst_days"], 50)


if __name__ == "__main__":
    unittest.main()
