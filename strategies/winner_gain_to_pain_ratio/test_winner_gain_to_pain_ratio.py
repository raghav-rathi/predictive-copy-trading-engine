"""Synthetic tests for winner_gain_to_pain_ratio. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_gain_to_pain_ratio.gain_to_pain import (
    analyze, gain_to_pain, period_table)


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


def monthly_frame(month_nets, per_month=10):
    """Split each month's net into per_month equal trades."""
    rows = []
    for i, net in enumerate(month_nets):
        month = f"2026-{i + 1:02d}-15"
        rows += [(month, net / per_month)] * per_month
    return frame(rows)


class TestGainToPainFn(unittest.TestCase):
    def test_known_value(self):
        # sum=150, losing sum=-50 -> 3.0
        self.assertAlmostEqual(gain_to_pain([100.0, -50.0, 100.0]), 3.0)
        # sum=0 -> 0.0
        self.assertAlmostEqual(gain_to_pain([50.0, -50.0]), 0.0)

    def test_negative_net_negative_ratio(self):
        self.assertAlmostEqual(gain_to_pain([10.0, -60.0]), -50.0 / 60.0)

    def test_no_losing_period_unbounded_none(self):
        self.assertIsNone(gain_to_pain([10.0, 20.0]))
        self.assertIsNone(gain_to_pain([0.0, 5.0]))

    def test_empty_none(self):
        self.assertIsNone(gain_to_pain([]))


class TestPeriodTable(unittest.TestCase):
    def test_monthly_aggregation(self):
        labels, vals = period_table(frame([
            ("2026-03-20", 100.0), ("2026-03-25", -30.0),
            ("2026-04-02", -10.0)]), "M")
        self.assertEqual(labels, ["2026-03", "2026-04"])
        self.assertEqual(vals, [70.0, -10.0])

    def test_daily_aggregation_and_bad_freq(self):
        labels, vals = period_table(frame([
            ("2026-03-20", 100.0), ("2026-03-20", -30.0),
            ("2026-03-22", 5.0)]), "D")
        self.assertEqual(labels, ["2026-03-20", "2026-03-22"])
        self.assertEqual(vals, [70.0, 5.0])
        with self.assertRaises(ValueError):
            period_table(frame([("2026-03-20", 1.0)]), "W")


class TestAnalyze(unittest.TestCase):
    def test_positive_book_passes(self):
        # Monthly nets +300, -100, +200, +100: sum 500, pain 100.
        a = analyze(monthly_frame([300.0, -100.0, 200.0, 100.0]))
        self.assertAlmostEqual(a["monthly"]["gain_to_pain"], 5.0)
        self.assertEqual(a["monthly"]["n_periods"], 4)
        self.assertEqual(a["monthly"]["n_losing_periods"], 1)
        self.assertEqual(a["monthly"]["worst_period"]["month"],
                         "2026-02")
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_weak_book_fails(self):
        # Monthly nets +100, -200, +150: sum 50, pain 200 -> 0.25.
        a = analyze(monthly_frame([100.0, -200.0, 150.0]))
        self.assertAlmostEqual(a["monthly"]["gain_to_pain"], 0.25)
        self.assertFalse(a["gate"]["passes"])

    def test_exactly_one_passes(self):
        # Sum 100, pain 100 -> ratio exactly at gate.
        a = analyze(monthly_frame([200.0, -100.0, 0.0, 0.0]))
        self.assertAlmostEqual(a["monthly"]["gain_to_pain"], 1.0)
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_no_losing_month_unbounded_passes(self):
        a = analyze(monthly_frame([100.0, 50.0, 25.0, 10.0]))
        self.assertIsNone(a["monthly"]["gain_to_pain"])
        self.assertTrue(a["monthly"]["unbounded"])
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(monthly_frame([300.0, -100.0], per_month=5))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_daily_secondary_and_table(self):
        a = analyze(monthly_frame([300.0, -100.0, 200.0, 100.0]))
        # All trades in a month share one exit day here.
        self.assertEqual(a["daily"]["n_periods"], 4)
        self.assertAlmostEqual(a["daily"]["gain_to_pain"], 5.0)
        self.assertEqual(len(a["monthly"]["table"]), 4)
        self.assertAlmostEqual(
            sum(r["net_pnl_usd"] for r in a["monthly"]["table"]),
            a["net_pnl_usd"])


if __name__ == "__main__":
    unittest.main()
