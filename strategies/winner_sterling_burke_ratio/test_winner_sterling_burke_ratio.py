"""Synthetic tests for winner_sterling_burke_ratio. No cache/network."""

import math
import unittest

import pandas as pd

from strategies.winner_sterling_burke_ratio.sterling_burke import (
    analyze, daily_equity, drawdown_episodes)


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


def daily_frame(day_nets, per_day=10, start="2026-03-15"):
    """Split each day's net into per_day equal trades."""
    base = pd.Timestamp(start, tz="UTC")
    rows = []
    for i, net in enumerate(day_nets):
        day = str((base + pd.Timedelta(days=i)).date())
        rows += [(day, net / per_day)] * per_day
    return frame(rows)


class TestDailyEquity(unittest.TestCase):
    def test_base_prepended_and_flat_carry(self):
        dates, eq = daily_equity(frame([
            ("2026-03-15", 100.0), ("2026-03-18", -40.0)]))
        self.assertEqual(dates, ["2026-03-14", "2026-03-15",
                                 "2026-03-16", "2026-03-17",
                                 "2026-03-18"])
        self.assertEqual(list(eq),
                         [10000.0, 10100.0, 10100.0, 10100.0,
                          10060.0])

    def test_empty(self):
        dates, eq = daily_equity(frame([]))
        self.assertEqual(dates, [])
        self.assertEqual(len(eq), 0)


class TestEpisodes(unittest.TestCase):
    def test_two_episodes_one_unrecovered(self):
        dates = [f"2026-03-{d:02d}" for d in range(14, 20)]
        eq = [10000.0, 11000.0, 10500.0, 11200.0, 10000.0, 10100.0]
        eps = drawdown_episodes(dates, eq)
        self.assertEqual(len(eps), 2)
        self.assertAlmostEqual(eps[0]["dd_fraction"], 500.0 / 11000.0)
        self.assertEqual(eps[0]["recovery_date"], "2026-03-17")
        self.assertAlmostEqual(eps[1]["dd_fraction"], 1200.0 / 11200.0)
        self.assertIsNone(eps[1]["recovery_date"])

    def test_opening_loss_is_episode_from_base(self):
        eps = drawdown_episodes(
            ["2026-03-14", "2026-03-15", "2026-03-16"],
            [10000.0, 9000.0, 10000.0])
        self.assertEqual(len(eps), 1)
        self.assertAlmostEqual(eps[0]["dd_fraction"], 0.1)

    def test_monotone_up_no_episodes(self):
        self.assertEqual(drawdown_episodes(
            ["a", "b", "c"], [10000.0, 10000.0, 10100.0]), [])


class TestAnalyze(unittest.TestCase):
    def test_known_ratios_single_episode(self):
        # Days: +1000, -500, +600. Equity 10000->11000->10500->
        # 11100; one episode dd=500/11000; net +1100, span 3d.
        a = analyze(daily_frame([1000.0, -500.0, 600.0],
                                per_day=15))
        ann = (1100.0 / 10000.0) / (3 / 365.25)
        dd = 500.0 / 11000.0
        self.assertEqual(a["n_episodes"], 1)
        self.assertAlmostEqual(a["annualized_return"], ann)
        # <3 episodes: Sterling denom = mean of all (= the one).
        self.assertAlmostEqual(a["sterling_ratio"], ann / dd)
        self.assertAlmostEqual(a["burke_ratio"], ann / math.sqrt(dd * dd))
        self.assertAlmostEqual(a["calmar_ratio"], ann / dd)
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_sterling_top3_vs_burke_all(self):
        # Four episodes of differing depth; Burke must use all
        # four, Sterling only the largest three.
        # Equity path via daily nets from 10000:
        # 11000, 9900 (dd .10), 11000, 10450 (dd .05),
        # 11000, 10780 (dd .02), 11000, 10890 (dd .01), 11000
        nets = [1000.0, -1100.0, 1100.0, -550.0, 550.0, -220.0,
                220.0, -110.0, 110.0]
        a = analyze(daily_frame(nets, per_day=5))
        self.assertEqual(a["n_episodes"], 4)
        self.assertAlmostEqual(a["sterling_denominator"],
                               (0.10 + 0.05 + 0.02) / 3)
        self.assertAlmostEqual(
            a["burke_denominator"],
            math.sqrt(0.10**2 + 0.05**2 + 0.02**2 + 0.01**2))
        self.assertAlmostEqual(a["max_dd_fraction"], 0.10)

    def test_no_drawdown_unbounded_passes(self):
        a = analyze(daily_frame([100.0, 50.0, 25.0], per_day=15))
        self.assertEqual(a["n_episodes"], 0)
        self.assertIsNone(a["sterling_ratio"])
        self.assertTrue(a["unbounded"])
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_losing_book_fails(self):
        a = analyze(daily_frame([-500.0, 100.0, -300.0],
                                per_day=15))
        self.assertLess(a["annualized_return"], 0)
        self.assertLess(a["sterling_ratio"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(daily_frame([1000.0, -500.0, 600.0],
                                per_day=5))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_span_and_end_equity(self):
        a = analyze(daily_frame([100.0, -40.0], per_day=20))
        self.assertEqual(a["span_days"], 2)
        self.assertEqual(a["first_exit_day"], "2026-03-15")
        self.assertEqual(a["last_exit_day"], "2026-03-16")
        self.assertAlmostEqual(a["end_equity_usd"], 10060.0)


if __name__ == "__main__":
    unittest.main()
