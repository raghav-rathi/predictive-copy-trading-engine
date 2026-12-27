"""Synthetic tests for carry_smoothed_gate. No cache/network."""

import unittest

import numpy as np

from strategies.carry_smoothed_gate.smoothed_gate import (
    gate_stats, run_lengths, trailing_mean)

H = 3_600_000
START = 1773525600000
GATE = 1.25e-5


class TestTrailingMean(unittest.TestCase):
    def test_causal_uses_only_past_hours(self):
        rates = np.concatenate([np.full(72, 2e-5), [1.0]])
        tm = trailing_mean(rates, 72)
        self.assertTrue(np.all(np.isnan(tm[:72])))
        # hour 72 sees hours 0..71 only, not its own spike
        self.assertAlmostEqual(tm[72], 2e-5)

    def test_known_values(self):
        rates = np.arange(10, dtype=float)
        tm = trailing_mean(rates, 3)
        self.assertAlmostEqual(tm[3], 1.0)   # mean(0,1,2)
        self.assertAlmostEqual(tm[9], 7.0)   # mean(6,7,8)

    def test_too_short(self):
        self.assertTrue(np.all(np.isnan(trailing_mean([1e-5] * 5, 72))))


class TestRunLengths(unittest.TestCase):
    def test_basic_and_gap(self):
        self.assertEqual(run_lengths([True, True, False, True]), [2, 1])
        t = START + np.array([0, 1, 3, 4]) * H
        self.assertEqual(run_lengths([True] * 4, t), [2, 2])


class TestGateStats(unittest.TestCase):
    def test_always_on_constant_default(self):
        rates = np.full(1000, GATE)
        s = gate_stats(rates, gate=GATE)
        self.assertEqual(s["share_on_of_defined"], 1.0)
        self.assertEqual(s["on_runs"], 1)
        self.assertEqual(s["on_run_median_hours"], 1000 - 72)
        self.assertAlmostEqual(s["forward_apr_on"], GATE * 8760)
        self.assertAlmostEqual(s["forward_apr_on"],
                               s["forward_apr_unconditional"])

    def test_never_on(self):
        s = gate_stats(np.zeros(1000), gate=GATE)
        self.assertEqual(s["on_hours"], 0)
        self.assertIsNone(s["on_run_median_hours"])
        self.assertIsNone(s["forward_apr_on"])
        self.assertEqual(s["forward_apr_unconditional"], 0.0)

    def test_gate_is_inclusive(self):
        # trailing mean exactly at gate counts ON (>=)
        s = gate_stats(np.full(200, GATE), gate=GATE)
        self.assertEqual(s["on_hours"], 200 - 72)

    def test_conditional_beats_unconditional_when_regime_persists(self):
        # 500h rich funding then 500h zero: ON hours sit in the
        # rich regime, forward APR conditional > unconditional
        rates = np.concatenate([np.full(500, 4e-5), np.zeros(500)])
        s = gate_stats(rates, gate=GATE)
        self.assertGreater(s["forward_apr_on"],
                           s["forward_apr_unconditional"])
        self.assertGreater(s["on_run_median_hours"], 72)

    def test_forward_window_excludes_tail(self):
        rates = np.full(72 + 168, 2e-5)
        s = gate_stats(rates, gate=GATE)
        self.assertEqual(s["eligible_hours"], 1)
        self.assertEqual(s["on_eligible_hours"], 1)


if __name__ == "__main__":
    unittest.main()
