"""Synthetic tests for carry_funding_drawdown. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_drawdown.funding_drawdown import (
    analyze_series, equity_stats)

H = 3_600_000
START = 1775001600000  # 2026-04-01T00:00:00Z


def t_of(n):
    return START + np.arange(n) * H


class TestFundingDrawdown(unittest.TestCase):
    def test_monotonic_income_no_drawdown(self):
        s = equity_stats(np.ones(10), t_of(10), 10_000.0)
        self.assertEqual(s["max_drawdown_usd"], 0.0)
        self.assertEqual(s["longest_underwater_hours"], 0)
        self.assertEqual(s["final_equity_usd"], 10.0)
        self.assertFalse(s["underwater_at_end"])

    def test_early_losses_draw_down_from_zero(self):
        s = equity_stats(np.array([-5.0, -5.0, 20.0]), t_of(3), 10_000.0)
        self.assertEqual(s["max_drawdown_usd"], 10.0)
        self.assertIsNone(s["max_dd_peak_t_ms"])  # peak is $0 start
        self.assertEqual(s["max_dd_trough_t_ms"], START + H)
        self.assertEqual(s["longest_underwater_hours"], 2)
        self.assertEqual(s["max_dd_peak_to_trough_hours"], 2)

    def test_peak_to_trough(self):
        s = equity_stats(np.array([10.0, -3.0, -4.0, 20.0]),
                         t_of(4), 10_000.0)
        self.assertEqual(s["max_drawdown_usd"], 7.0)
        self.assertEqual(s["max_dd_peak_t_ms"], START)
        self.assertEqual(s["max_dd_trough_t_ms"], START + 2 * H)
        self.assertEqual(s["longest_underwater_hours"], 2)

    def test_longest_underwater_run(self):
        # Equity 10,9,11,10,9,8,18: underwater runs of 1 then 3.
        s = equity_stats(np.array([10.0, -1.0, 2.0, -1.0, -1.0,
                                   -1.0, 10.0]), t_of(7), 10_000.0)
        self.assertEqual(s["max_drawdown_usd"], 3.0)
        self.assertEqual(s["longest_underwater_hours"], 3)
        self.assertEqual(s["underwater_hours_total"], 4)

    def test_underwater_at_end(self):
        s = equity_stats(np.array([10.0, -2.0, -3.0]), t_of(3), 10_000.0)
        self.assertTrue(s["underwater_at_end"])
        self.assertEqual(s["current_drawdown_usd"], 5.0)
        self.assertEqual(s["final_equity_usd"], 5.0)

    def test_exact_recovery_ends_underwater(self):
        s = equity_stats(np.array([10.0, -5.0, 5.0, -1.0, 1.0]),
                         t_of(5), 10_000.0)
        self.assertEqual(s["longest_underwater_hours"], 1)
        self.assertEqual(s["max_drawdown_usd"], 5.0)

    def test_drag_exactly_offsets_funding(self):
        rate = 0.02 / 8760.0  # 2% APR funding = 2%/yr drag
        a = analyze_series("X", t_of(100), np.full(100, rate))
        self.assertAlmostEqual(a["apr_pct"], 2.0)
        self.assertAlmostEqual(a["apr_after_drag_pct"], 0.0)
        self.assertAlmostEqual(a["after_drag"]["final_equity_usd"], 0.0)
        self.assertAlmostEqual(a["after_drag"]["max_drawdown_usd"], 0.0)
        self.assertEqual(a["after_drag"]["longest_underwater_hours"], 0)

    def test_drag_with_zero_funding(self):
        a = analyze_series("X", t_of(100), np.zeros(100))
        expected = 100 * 10_000.0 * 0.02 / 8760.0
        self.assertAlmostEqual(a["after_drag"]["max_drawdown_usd"],
                               expected)
        self.assertAlmostEqual(
            a["after_drag"]["max_drawdown_pct_of_notional"],
            expected / 10_000.0 * 100.0)
        self.assertEqual(a["after_drag"]["longest_underwater_hours"], 100)
        self.assertEqual(a["gross"]["max_drawdown_usd"], 0.0)

    def test_pct_of_basket_notional(self):
        # $600 up then $300 down on $30k = 1.0% max drawdown.
        a = analyze_series("BASKET", t_of(2), np.array([0.02, -0.01]),
                           notional_usd=30_000.0)
        self.assertAlmostEqual(a["gross"]["max_drawdown_usd"], 300.0)
        self.assertAlmostEqual(
            a["gross"]["max_drawdown_pct_of_notional"], 1.0)

    def test_empty_series(self):
        s = equity_stats(np.array([]), np.array([], dtype=np.int64),
                         10_000.0)
        self.assertEqual(s["max_drawdown_usd"], 0.0)
        a = analyze_series("X", np.array([], dtype=np.int64),
                           np.array([], dtype=float))
        self.assertEqual(a["hours"], 0)
        self.assertEqual(a["net_income_usd"], 0.0)


if __name__ == "__main__":
    unittest.main()
