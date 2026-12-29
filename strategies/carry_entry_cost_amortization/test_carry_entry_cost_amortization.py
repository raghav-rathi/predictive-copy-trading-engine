"""Synthetic tests for carry_entry_cost_amortization.

No cache/network."""

import unittest

import numpy as np

from strategies.carry_entry_cost_amortization.entry_amortization import (
    breakeven_days, daily_net_accrual, evaluate_gate,
    realized_breakeven_days, summarize_breakevens,
    summarize_realized)


class TestDailyAccrual(unittest.TestCase):
    def test_blocks_and_drag(self):
        # 48h at 1bp/h, drag 0: each day accrues 24bp
        daily = daily_net_accrual(np.full(48, 1e-4), drag_apr=0.0)
        self.assertEqual(len(daily), 2)
        self.assertAlmostEqual(daily[0], 24e-4)
        # 2%/yr drag costs 0.02*24/8760 per day
        daily = daily_net_accrual(np.full(24, 1e-4), drag_apr=0.02)
        self.assertAlmostEqual(daily[0], 24e-4 - 0.02 * 24 / 8760)

    def test_trailing_partial_block_dropped(self):
        daily = daily_net_accrual(np.full(50, 1e-4), drag_apr=0.0)
        self.assertEqual(len(daily), 2)

    def test_too_short_raises(self):
        with self.assertRaises(ValueError):
            daily_net_accrual(np.full(23, 1e-4))


class TestBreakeven(unittest.TestCase):
    def test_arithmetic_and_inf(self):
        be = breakeven_days(np.array([1.5e-4, 0.0, -1e-4]), 9.0)
        self.assertAlmostEqual(be[0], 6.0)      # 9bp / 1.5bp/day
        self.assertTrue(np.isinf(be[1]))
        self.assertTrue(np.isinf(be[2]))

    def test_cost_models_scale(self):
        daily = np.array([1e-4])
        self.assertAlmostEqual(
            breakeven_days(daily, 3.0)[0], 3.0)
        self.assertAlmostEqual(
            breakeven_days(daily, 11.0)[0], 11.0)

    def test_summary_quantiles_and_shares(self):
        # accruals giving breakevens 1..10 days at 10bp, +1 inf
        daily = np.array([10e-4 / d for d in range(1, 11)]
                         + [-1e-4])
        s = summarize_breakevens(daily, 10.0)
        self.assertEqual(s["n_entry_days"], 11)
        self.assertAlmostEqual(s["median_days"], 5.5)
        self.assertAlmostEqual(s["p10_days"], 1.9)
        self.assertAlmostEqual(s["p90_days"], 9.1)
        self.assertAlmostEqual(s["share_gt_30d"], 1 / 11)
        self.assertAlmostEqual(s["share_gt_90d"], 1 / 11)
        self.assertAlmostEqual(
            s["share_nonpositive_accrual"], 1 / 11)

    def test_summary_no_positive_raises(self):
        with self.assertRaises(ValueError):
            summarize_breakevens(np.array([-1e-4, 0.0]), 9.0)


class TestRealized(unittest.TestCase):
    def test_constant_rate(self):
        # 0.5bp/h net, 9bp cost -> 18h = 0.75d from any start
        rates = np.full(24 * 10, 0.5e-4)
        be = realized_breakeven_days(rates, 9.0, drag_apr=0.0)
        self.assertTrue(np.allclose(be[:9], 0.75))
        # last block start has only 24h left: 12bp >= 9bp, still ok
        self.assertAlmostEqual(be[-1], 0.75)

    def test_censored_when_never_covers(self):
        rates = np.full(24 * 5, -1e-4)
        be = realized_breakeven_days(rates, 9.0, drag_apr=0.0)
        self.assertTrue(np.all(np.isinf(be)))
        s = summarize_realized(rates, 9.0)
        self.assertAlmostEqual(s["share_censored"], 1.0)
        self.assertIsNone(s["median_days"])

    def test_drag_delays_realized(self):
        rates = np.full(24 * 30, 1e-4)
        no_drag = realized_breakeven_days(rates, 9.0, drag_apr=0.0)
        drag = realized_breakeven_days(rates, 9.0, drag_apr=0.02)
        self.assertGreater(drag[0], no_drag[0])


class TestGate(unittest.TestCase):
    def _summary(self, median, p90):
        return {"median_days": median, "p90_days": p90,
                "share_nonpositive_accrual": 0.0}

    def test_pass(self):
        self.assertTrue(evaluate_gate(self._summary(6.0, 40.0))["passes"])

    def test_fail_median(self):
        self.assertFalse(
            evaluate_gate(self._summary(14.0, 40.0))["passes"])

    def test_fail_p90(self):
        self.assertFalse(
            evaluate_gate(self._summary(6.0, 60.0))["passes"])


if __name__ == "__main__":
    unittest.main()
