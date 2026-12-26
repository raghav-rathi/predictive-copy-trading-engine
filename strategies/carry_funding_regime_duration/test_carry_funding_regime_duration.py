"""Synthetic tests for carry_funding_regime_duration. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_regime_duration.regime_duration import (
    regime_stats, run_lengths)

H = 3_600_000
START = 1773525600000
GATE = 2.5e-5


class TestRunLengths(unittest.TestCase):
    def test_basic(self):
        mask = [True, True, False, True, False, True, True, True]
        self.assertEqual(run_lengths(mask), [2, 1, 3])

    def test_empty_and_none(self):
        self.assertEqual(run_lengths([]), [])
        self.assertEqual(run_lengths([False, False]), [])

    def test_all_true(self):
        self.assertEqual(run_lengths([True] * 5), [5])

    def test_time_gap_breaks_run(self):
        t = START + np.array([0, 1, 2, 4, 5]) * H
        self.assertEqual(run_lengths([True] * 5, t), [3, 2])


class TestRegimeStats(unittest.TestCase):
    def test_known_runs(self):
        # 30h above, 10h below, 200h above, 5h negative
        rates = np.concatenate([
            np.full(30, 5e-5), np.full(10, 1e-5),
            np.full(200, 5e-5), np.full(5, -1e-5)])
        s = regime_stats(rates, gate=GATE)
        a = s["above_gate"]
        self.assertEqual(a["runs"], 2)
        self.assertEqual(a["run_median_hours"], 115.0)
        self.assertEqual(a["run_max_hours"], 200)
        self.assertAlmostEqual(a["share_of_hours"], 230 / 245)
        self.assertEqual(a["p_run_ge_24h"], 1.0)
        self.assertEqual(a["p_run_ge_168h"], 0.5)
        self.assertAlmostEqual(
            a["entries_per_year_at_run_starts"],
            2 / (245 / 8760.0))
        neg = s["negative"]
        self.assertEqual(neg["runs"], 1)
        self.assertEqual(neg["run_max_hours"], 5)

    def test_gate_is_strict(self):
        rates = np.full(10, GATE)    # equal to gate: not above
        s = regime_stats(rates, gate=GATE)
        self.assertEqual(s["above_gate"]["runs"], 0)
        self.assertIsNone(s["above_gate"]["run_median_hours"])
        self.assertEqual(s["above_gate"]["share_of_hours"], 0.0)

    def test_zero_is_not_negative(self):
        s = regime_stats(np.zeros(10), gate=GATE)
        self.assertEqual(s["negative"]["runs"], 0)

    def test_short_runs_median(self):
        rates = np.tile([5e-5, 5e-5, 0.0], 100)  # 2h runs
        s = regime_stats(rates, gate=GATE)
        self.assertEqual(s["above_gate"]["runs"], 100)
        self.assertEqual(s["above_gate"]["run_median_hours"], 2.0)
        self.assertEqual(s["above_gate"]["p_run_ge_24h"], 0.0)

    def test_p90(self):
        # separated runs of length 1..10
        parts = []
        for k in range(1, 11):
            parts.append(np.full(k, 5e-5))
            parts.append(np.zeros(1))
        s = regime_stats(np.concatenate(parts), gate=GATE)
        self.assertEqual(s["above_gate"]["runs"], 10)
        self.assertAlmostEqual(s["above_gate"]["run_p90_hours"], 9.1)


if __name__ == "__main__":
    unittest.main()
