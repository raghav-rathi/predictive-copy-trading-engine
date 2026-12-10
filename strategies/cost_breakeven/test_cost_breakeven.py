"""Unit tests for cost_breakeven. Synthetic only: no cache, no network.

Run from repo root:
    python3 -m unittest discover -s strategies/cost_breakeven -t .
"""

import unittest

import numpy as np
import pandas as pd

from strategies.cost_breakeven import risk, sweep


class TestCostSplit(unittest.TestCase):
    def test_haircut_point_9bp(self):
        self.assertAlmostEqual(risk.slippage_bp_per_side(9.0), 3.0)
        r = risk.risk_for_rt("hammer", 9.0)
        self.assertAlmostEqual(r.fee_rate, 0.00015)
        self.assertAlmostEqual(r.slippage_rate, 0.00030)

    def test_naive_maker_3bp_zero_slippage(self):
        self.assertAlmostEqual(risk.slippage_bp_per_side(3.0), 0.0)

    def test_zero_rt_negative_slippage_anchor(self):
        self.assertAlmostEqual(risk.slippage_bp_per_side(0.0), -1.5)

    def test_taker_equivalent_11bp_total(self):
        r = risk.risk_for_rt("day_of_week_effect", 11.0)
        total_bp = (r.fee_rate + r.slippage_rate) * 2 * 1e4
        self.assertAlmostEqual(total_bp, 11.0)

    def test_only_cost_rates_change(self):
        base = risk.BASE_RISKS["hammer"]
        swept = risk.risk_for_rt("hammer", 30.0)
        self.assertEqual(swept.stop_atr_mult, base.stop_atr_mult)
        self.assertEqual(swept.trail_atr_mult, base.trail_atr_mult)
        self.assertEqual(swept.max_hold_bars, base.max_hold_bars)
        self.assertEqual(swept.risk_frac, base.risk_frac)
        self.assertEqual(swept.max_leverage, base.max_leverage)


class TestSummariseTrades(unittest.TestCase):
    def _trades(self):
        return pd.DataFrame({
            "net_pnl": [100.0, -50.0, 25.0],
            "gross_pnl": [110.0, -40.0, 30.0],
            "fees_usd": [10.0, 10.0, 5.0],
            "entry_px": [100.0, 100.0, 50.0],
            "qty": [100.0, 100.0, 100.0],  # notionals 10k, 10k, 5k
        })

    def test_aggregates(self):
        s = sweep.summarise_trades(self._trades())
        self.assertEqual(s["trades"], 3)
        self.assertEqual(s["wins"], 2)
        self.assertAlmostEqual(s["win_rate"], 2 / 3)
        self.assertAlmostEqual(s["net_pnl_usd"], 75.0)
        self.assertAlmostEqual(s["gross_pnl_usd"], 100.0)
        self.assertAlmostEqual(s["total_fees_usd"], 25.0)
        self.assertAlmostEqual(s["profit_factor"], 125.0 / 50.0)
        self.assertAlmostEqual(s["expectancy_usd"], 25.0)

    def test_expectancy_bp_is_mean_of_per_trade_bp(self):
        s = sweep.summarise_trades(self._trades())
        # per-trade bp: +100, -50, +50 -> mean 33.33
        self.assertAlmostEqual(s["expectancy_bp_per_trade"], 100.0 / 3)
        self.assertAlmostEqual(s["avg_entry_notional_usd"], 25_000.0 / 3)

    def test_empty_frame(self):
        s = sweep.summarise_trades(pd.DataFrame())
        self.assertEqual(s["trades"], 0)
        self.assertEqual(s["net_pnl_usd"], 0.0)


class TestBreakeven(unittest.TestCase):
    def test_linear_interpolation(self):
        pts = [(0.0, 300.0), (10.0, 100.0), (20.0, -100.0)]
        self.assertAlmostEqual(sweep.breakeven_rt_bp(pts), 15.0)

    def test_exact_zero_grid_point(self):
        self.assertEqual(sweep.breakeven_rt_bp([(9.0, 50.0), (12.0, 0.0)]), 12.0)

    def test_no_crossing_still_positive(self):
        self.assertIsNone(sweep.breakeven_rt_bp([(0.0, 10.0), (60.0, 1.0)]))

    def test_no_crossing_already_negative(self):
        self.assertIsNone(sweep.breakeven_rt_bp([(0.0, -10.0), (60.0, -20.0)]))

    def test_bracket_is_first_crossing(self):
        pts = [(0.0, 100.0), (10.0, -50.0), (20.0, 10.0), (30.0, -10.0)]
        self.assertEqual(sweep.sign_change_bracket(pts), (0.0, 100.0, 10.0, -50.0))

    def test_margin_of_safety(self):
        m = sweep.margin_of_safety(27.0)
        self.assertAlmostEqual(m["margin_bp"], 18.0)
        self.assertAlmostEqual(m["margin_multiple"], 3.0)
        self.assertIsNone(sweep.margin_of_safety(None)["margin_bp"])


class TestGate(unittest.TestCase):
    def test_pass_at_bars(self):
        g = sweep.evaluate_gate({"combined": 25.0,
                                 "day_of_week_effect": 15.0, "hammer": 40.0})
        self.assertTrue(g["passes"])

    def test_combined_below_bar_fails(self):
        g = sweep.evaluate_gate({"combined": 24.9,
                                 "day_of_week_effect": 30.0, "hammer": 30.0})
        self.assertFalse(g["passes"])
        self.assertFalse(g["combined_ge_25bp"])

    def test_one_underlying_below_bar_fails(self):
        g = sweep.evaluate_gate({"combined": 40.0,
                                 "day_of_week_effect": 30.0, "hammer": 14.0})
        self.assertFalse(g["passes"])
        self.assertFalse(g["hammer_ge_15bp"])

    def test_beyond_sweep_inf_passes(self):
        g = sweep.evaluate_gate({"combined": float("inf"),
                                 "day_of_week_effect": float("inf"),
                                 "hammer": 20.0})
        self.assertTrue(g["passes"])

    def test_none_fails(self):
        g = sweep.evaluate_gate({"combined": None,
                                 "day_of_week_effect": 30.0, "hammer": 30.0})
        self.assertFalse(g["passes"])


class TestSharpeMaxdd(unittest.TestCase):
    def test_flat_equity(self):
        sharpe, dd = sweep.sharpe_maxdd(pd.Series([100.0] * 10))
        self.assertEqual(sharpe, 0.0)
        self.assertEqual(dd, 0.0)

    def test_known_drawdown(self):
        _, dd = sweep.sharpe_maxdd(pd.Series([100.0, 120.0, 90.0, 110.0]))
        self.assertAlmostEqual(dd, -25.0)


if __name__ == "__main__":
    unittest.main()
