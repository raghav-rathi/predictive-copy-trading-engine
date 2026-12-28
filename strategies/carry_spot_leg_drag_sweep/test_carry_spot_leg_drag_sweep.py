"""Synthetic tests for carry_spot_leg_drag_sweep.

No cache/network."""

import unittest

from strategies.carry_spot_leg_drag_sweep.drag_sweep import (
    affine_check, breakeven_drag, drag_sweep, evaluate_gate, net_apr)

NOTIONAL = 30_000.0


class TestNetApr(unittest.TestCase):
    def test_arithmetic_one_year(self):
        # funding $2,400 on $30k over 1y, 2% drag, 9bp RT
        apr = net_apr(2400.0, 0.02, 9.0, NOTIONAL, 1.0)
        self.assertAlmostEqual(apr, 0.08 - 0.02 - 0.0009)

    def test_fees_amortise_over_years(self):
        half = net_apr(1200.0, 0.0, 9.0, NOTIONAL, 0.5)
        full = net_apr(2400.0, 0.0, 9.0, NOTIONAL, 1.0)
        self.assertAlmostEqual(half, 0.08 - 0.0018)
        self.assertAlmostEqual(full, 0.08 - 0.0009)

    def test_taker_costs_more(self):
        self.assertLess(net_apr(2400.0, 0.02, 11.0, NOTIONAL, 1.0),
                        net_apr(2400.0, 0.02, 9.0, NOTIONAL, 1.0))

    def test_invalid_args(self):
        with self.assertRaises(ValueError):
            net_apr(0.0, 0.02, 9.0, NOTIONAL, 0.0)
        with self.assertRaises(ValueError):
            net_apr(0.0, 0.02, 9.0, 0.0, 1.0)


class TestSweepAndAffine(unittest.TestCase):
    def test_sweep_grid_and_monotonic(self):
        sweep = drag_sweep(2400.0, years=1.0)
        self.assertEqual([p["drag_apr"] for p in sweep],
                         [0.0, 0.005, 0.01, 0.015, 0.02, 0.025,
                          0.03, 0.04, 0.05])
        aprs = [p["net_apr"] for p in sweep]
        self.assertTrue(all(b < a for a, b in zip(aprs, aprs[1:])))

    def test_affine_slope_minus_one(self):
        check = affine_check(drag_sweep(2400.0, years=0.79))
        self.assertTrue(check["is_affine_slope_minus_one"])
        self.assertLess(check["max_abs_slope_plus_one"], 1e-9)


class TestBreakeven(unittest.TestCase):
    def test_interpolated_breakevens(self):
        # APR(drag) = 0.0791 - drag over 1y
        sweep = drag_sweep(2400.0, years=1.0)
        be_gate = breakeven_drag(sweep, 0.045)
        self.assertAlmostEqual(be_gate["drag_apr"], 0.0791 - 0.045)
        self.assertFalse(be_gate["extrapolated"])
        be_zero = breakeven_drag(sweep, 0.0)
        self.assertAlmostEqual(be_zero["drag_apr"], 0.0791)
        self.assertTrue(be_zero["extrapolated"])   # beyond 5% grid

    def test_breakeven_below_grid_extrapolates(self):
        # thin funding: APR at 0 drag already under the gate
        sweep = drag_sweep(900.0, years=1.0)       # APR0 = 2.91%
        be = breakeven_drag(sweep, 0.045)
        self.assertAlmostEqual(be["drag_apr"], 0.0291 - 0.045)
        self.assertTrue(be["extrapolated"])
        self.assertLess(be["drag_apr"], 0.0)

    def test_exact_grid_point(self):
        sweep = drag_sweep(2400.0, years=1.0)
        target = [p for p in sweep if p["drag_apr"] == 0.02][0]["net_apr"]
        be = breakeven_drag(sweep, target)
        self.assertAlmostEqual(be["drag_apr"], 0.02)
        self.assertFalse(be["extrapolated"])

    def test_too_few_points(self):
        with self.assertRaises(ValueError):
            breakeven_drag([{"drag_apr": 0.0, "net_apr": 0.05}], 0.0)


class TestGate(unittest.TestCase):
    def test_pass(self):
        # APR at 3% drag = 0.0791 - 0.03 = 4.91% >= 4.5%
        g = evaluate_gate(drag_sweep(2400.0, years=1.0))
        self.assertTrue(g["passes"])
        self.assertAlmostEqual(g["net_apr_at_gate_drag"], 0.0491)

    def test_fail(self):
        # APR at 3% drag = 0.0591 - 0.03 = 2.91% < 4.5%
        g = evaluate_gate(drag_sweep(1800.0, years=1.0))
        self.assertFalse(g["passes"])

    def test_missing_gate_drag_point_fails_closed(self):
        sweep = drag_sweep(2400.0, drags=(0.0, 0.02), years=1.0)
        g = evaluate_gate(sweep)
        self.assertIsNone(g["net_apr_at_gate_drag"])
        self.assertFalse(g["passes"])


if __name__ == "__main__":
    unittest.main()
