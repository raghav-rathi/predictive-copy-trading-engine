"""Synthetic tests for winner_quarterly_stability. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_quarterly_stability.quarterly_stability import (
    analyze, bucket_stats, quarter_label)


def ms(date):
    return int(pd.Timestamp(date, tz="UTC").timestamp() * 1000)


def frame(rows):
    """rows: list of (exit_date_str, net_pnl)."""
    n = len(rows)
    return pd.DataFrame({
        "net_pnl": [r[1] for r in rows],
        "gross_pnl": [r[1] for r in rows],
        "fees_usd": [0.0] * n,
        "entry_t": [ms(r[0]) - 3_600_000 for r in rows],
        "exit_t": [ms(r[0]) for r in rows],
        "coin": ["BTC"] * n})


def quarter_frame(quarter_nets, per_quarter=25):
    """Split each quarter's net into per_quarter equal trades.
    Quarter exit dates: Q1 Mar 20, Q2 May 15, Q3 Aug 15, Q4 Nov 15."""
    dates = ["2026-03-20", "2026-05-15", "2026-08-15", "2026-11-15"]
    rows = []
    for date, net in zip(dates, quarter_nets):
        rows += [(date, net / per_quarter)] * per_quarter
    return frame(rows)


class TestQuarterLabel(unittest.TestCase):
    def test_labels(self):
        for date, lab in [("2026-01-01", "2026Q1"),
                          ("2026-03-31", "2026Q1"),
                          ("2026-04-01", "2026Q2"),
                          ("2026-09-30", "2026Q3"),
                          ("2026-12-29", "2026Q4")]:
            self.assertEqual(
                quarter_label(pd.Timestamp(date, tz="UTC")), lab)


class TestBucketStats(unittest.TestCase):
    def test_known_values(self):
        s = bucket_stats([100.0, -50.0, 50.0, -25.0])
        self.assertEqual(s["trades"], 4)
        self.assertAlmostEqual(s["win_rate"], 0.5)
        self.assertAlmostEqual(s["net_pnl_usd"], 75.0)
        self.assertAlmostEqual(s["profit_factor"], 2.0)
        self.assertAlmostEqual(s["expectancy_usd"], 18.75)

    def test_no_losers_pf_none_and_empty(self):
        self.assertIsNone(bucket_stats([10.0, 20.0])["profit_factor"])
        s = bucket_stats([])
        self.assertEqual(s["trades"], 0)
        self.assertEqual(s["expectancy_usd"], 0.0)


class TestAnalyze(unittest.TestCase):
    def test_all_quarters_positive_passes(self):
        a = analyze(quarter_frame([250.0, 500.0, 125.0, 375.0]))
        self.assertEqual(sorted(a["quarters"]),
                         ["2026Q1", "2026Q2", "2026Q3", "2026Q4"])
        self.assertTrue(a["quarters"]["2026Q1"]["partial"])
        self.assertFalse(a["quarters"]["2026Q2"]["partial"])
        self.assertTrue(a["quarters"]["2026Q4"]["partial"])
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertAlmostEqual(
            sum(q["net_pnl_usd"] for q in a["quarters"].values()),
            a["net_pnl_usd"])

    def test_one_negative_quarter_fails(self):
        a = analyze(quarter_frame([250.0, -500.0, 125.0, 375.0]))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["failing_quarters"], ["2026Q2"])

    def test_small_negative_quarter_not_gated(self):
        # Q1 stub with only 10 trades, negative: below the 20-trade
        # gate floor, so it cannot fail the gate (but is reported).
        rows = [("2026-03-20", -10.0)] * 10
        rows += [("2026-05-15", 10.0)] * 25
        a = analyze(frame(rows))
        self.assertEqual(a["quarters"]["2026Q1"]["trades"], 10)
        self.assertLess(a["quarters"]["2026Q1"]["expectancy_usd"], 0)
        self.assertEqual(a["gate"]["qualifying_quarters"], ["2026Q2"])
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_exactly_zero_expectancy_fails(self):
        a = analyze(quarter_frame([250.0, 0.0, 125.0, 375.0]))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["failing_quarters"], ["2026Q2"])

    def test_no_qualifying_quarter_fails_closed(self):
        a = analyze(quarter_frame([250.0, 500.0], per_quarter=10))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"],
                         "no quarter with >=20 trades")


if __name__ == "__main__":
    unittest.main()
