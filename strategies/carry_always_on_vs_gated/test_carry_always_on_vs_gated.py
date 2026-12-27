"""Synthetic tests for carry_always_on_vs_gated. No cache/network."""

import unittest

import numpy as np

from strategies.carry_always_on_vs_gated.always_on_vs_gated import (
    book_stats, gated_schedule, trailing_mean)

NOTIONAL = 30_000.0


class TestTrailingMean(unittest.TestCase):
    def test_causal(self):
        rates = np.concatenate([np.full(72, 2e-5), [1.0]])
        tm = trailing_mean(rates, 72)
        self.assertTrue(np.all(np.isnan(tm[:72])))
        self.assertAlmostEqual(tm[72], 2e-5)


class TestGatedSchedule(unittest.TestCase):
    def test_enters_after_trailing_window_and_holds(self):
        rates = np.full(1000, 2e-5)
        deployed, rts, trades = gated_schedule(rates)
        self.assertEqual(trades, [(72, 1000)])
        self.assertEqual(rts, 1)
        self.assertEqual(int(deployed.sum()), 1000 - 72)

    def test_never_enters_below_gate(self):
        deployed, rts, trades = gated_schedule(np.full(1000, 1e-5))
        self.assertEqual((rts, trades), (0, []))
        self.assertEqual(int(deployed.sum()), 0)

    def test_min_hold_then_exit_on_negative_trailing(self):
        # rich 200h, then deeply negative: trailing mean turns
        # negative well before min hold from entry at 72 expires
        rates = np.concatenate([np.full(200, 2e-5),
                                np.full(800, -1e-4)])
        deployed, rts, trades = gated_schedule(rates)
        self.assertEqual(rts, 1)
        entry, exit_ = trades[0]
        self.assertEqual(entry, 72)
        self.assertGreaterEqual(exit_ - entry, 168)
        self.assertFalse(deployed[exit_])

    def test_reentry_after_exit(self):
        rates = np.concatenate([np.full(300, 3e-5),
                                np.full(300, -3e-5),
                                np.full(600, 3e-5)])
        _, rts, trades = gated_schedule(rates)
        self.assertEqual(rts, 2)
        self.assertLess(trades[0][1], trades[1][0])


class TestBookStats(unittest.TestCase):
    def test_always_on_arithmetic(self):
        rates = np.full(8760, 1.25e-5)     # exactly one year
        s = book_stats(rates, np.ones(8760, bool), 1, 9.0, NOTIONAL)
        self.assertAlmostEqual(s["funding_income_usd"],
                               1.25e-5 * 8760 * NOTIONAL)
        self.assertAlmostEqual(s["spot_drag_usd"], 0.02 * NOTIONAL)
        self.assertAlmostEqual(s["fees_usd"], 27.0)
        self.assertAlmostEqual(
            s["net_apr_total_capital"],
            1.25e-5 * 8760 - 0.02 - 27.0 / NOTIONAL)
        self.assertEqual(s["deployed_share"], 1.0)

    def test_drag_and_fees_scale_with_deployment(self):
        rates = np.full(8760, 1.25e-5)
        half = np.zeros(8760, bool); half[:4380] = True
        s = book_stats(rates, half, 2, 11.0, NOTIONAL)
        self.assertAlmostEqual(s["spot_drag_usd"], 0.01 * NOTIONAL)
        self.assertAlmostEqual(s["fees_usd"], 2 * 0.0011 * NOTIONAL)
        self.assertAlmostEqual(s["deployed_share"], 0.5)
        # deployed APR uses deployed capital-time only
        self.assertAlmostEqual(
            s["net_apr_deployed_capital_time"],
            s["net_usd"] / (NOTIONAL * 0.5))

    def test_zero_deployment(self):
        s = book_stats(np.zeros(100), np.zeros(100, bool), 0,
                       9.0, NOTIONAL)
        self.assertEqual(s["net_usd"], 0.0)
        self.assertIsNone(s["net_apr_deployed_capital_time"])


if __name__ == "__main__":
    unittest.main()
