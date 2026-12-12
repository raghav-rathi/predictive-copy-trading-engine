"""Unit tests for cost_curve_winners. Synthetic only: no network,
no data/ cache.

Run from repo root:
    python3 -m unittest strategies.cost_curve_winners.test_cost_curve_winners
"""

import unittest

import numpy as np
import pandas as pd

from strategies.backtest import run_backtest
from strategies.cost_curve_winners import curve


class TestCostSplit(unittest.TestCase):
    def test_grid_and_reference_points(self):
        self.assertEqual(curve.PRIMARY_GRID_BP,
                         [0.0, 3.0, 5.0, 7.0, 9.0, 11.0, 15.0, 20.0, 30.0])
        # 9bp RT = haircut model: 1.5 fee + 3.0 haircut per side.
        r = curve.risk_for_rt("hammer", 9.0)
        self.assertAlmostEqual(r.fee_rate, 0.00015)
        self.assertAlmostEqual(r.slippage_rate, 0.00030)
        # 0bp anchor: negative slippage offsets the fixed maker fee.
        r0 = curve.risk_for_rt("hammer", 0.0)
        self.assertAlmostEqual(r0.fee_rate + r0.slippage_rate, 0.0)
        # Per-side sum is RT/2 at every grid point (split-invariant).
        for rt in curve.PRIMARY_GRID_BP + curve.EXTENSION_GRID_BP:
            r = curve.risk_for_rt("day_of_week_effect", rt)
            self.assertAlmostEqual((r.fee_rate + r.slippage_rate) * 2,
                                   rt / 10_000.0)

    def test_only_costs_change(self):
        base = curve.risk_for_rt("hammer", 9.0)
        dear = curve.risk_for_rt("hammer", 30.0)
        for field in ("stop_atr_mult", "trail_atr_mult", "max_hold_bars",
                      "risk_frac", "max_leverage"):
            self.assertEqual(getattr(base, field), getattr(dear, field))


class TestBreakevenMath(unittest.TestCase):
    def test_interpolation(self):
        pts = [(30.0, 100.0), (45.0, 10.0), (50.0, -40.0)]
        self.assertAlmostEqual(curve.breakeven_rt_bp(pts), 46.0)
        self.assertEqual(curve.sign_change_bracket(pts),
                         (45.0, 10.0, 50.0, -40.0))

    def test_no_crossing(self):
        self.assertIsNone(curve.breakeven_rt_bp([(0.0, 5.0), (30.0, 1.0)]))
        self.assertIsNone(curve.breakeven_rt_bp([(0.0, -5.0), (30.0, -9.0)]))

    def test_monotone(self):
        self.assertTrue(curve.is_monotone_decreasing(
            [(0.0, 10.0), (9.0, 5.0), (30.0, 5.0)]))
        self.assertFalse(curve.is_monotone_decreasing(
            [(0.0, 10.0), (9.0, 12.0)]))

    def test_gate(self):
        self.assertTrue(curve.evaluate_gate(45.4, 100.0)["passes"])
        self.assertTrue(curve.evaluate_gate(15.0, 100.0)["passes"])
        self.assertFalse(curve.evaluate_gate(14.9, 100.0)["passes"])
        # Beyond sweep but positive at 0bp passes; negative at 0 fails.
        self.assertTrue(curve.evaluate_gate(None, 100.0)["passes"])
        self.assertFalse(curve.evaluate_gate(None, -1.0)["passes"])
        self.assertFalse(curve.evaluate_gate(45.4, -1.0)["passes"])


class TestSweepMechanics(unittest.TestCase):
    def test_net_decreases_with_cost_same_trades(self):
        n = 300
        close = 100.0 + np.cumsum(np.full(n, 0.05))
        df = pd.DataFrame({
            "t": np.arange(n) * 3_600_000,
            "o": close, "h": close + 0.2, "l": close - 0.2,
            "c": close, "v": np.ones(n),
            "long_entry": np.zeros(n, bool), "short_entry": np.zeros(n, bool),
            "long_exit": np.zeros(n, bool), "short_exit": np.zeros(n, bool),
        })
        df.loc[50, "long_entry"] = True
        df.loc[150, "long_exit"] = True
        nets = []
        for rt in (0.0, 9.0, 30.0):
            res = run_backtest(df, curve.risk_for_rt("hammer", rt),
                               warmup=0, use_funding=False)
            self.assertEqual(len(res.trades), 1)  # cost-invariant count
            nets.append(res.trades["net_pnl"].sum())
        self.assertGreater(nets[0], nets[1])
        self.assertGreater(nets[1], nets[2])


if __name__ == "__main__":
    unittest.main()
