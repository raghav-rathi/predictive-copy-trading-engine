"""Synthetic tests for carry_funding_gap_audit. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_gap_audit.gap_audit import (
    audit_series, longest_run)

H = 3_600_000
START = 1773525600000


def _series(n=100, rate=1e-5):
    t = START + np.arange(n) * H
    r = np.full(n, rate) + np.arange(n) * 1e-9  # all distinct
    return t, r


class TestCleanSeries(unittest.TestCase):
    def test_clean(self):
        t, r = _series()
        a = audit_series(t, r, START, START + 100 * H)
        self.assertEqual(a["expected_slots"], 100)
        self.assertEqual(a["rows_present"], 100)
        self.assertEqual(a["missing_hours"], 0)
        self.assertEqual(a["duplicate_rows"], 0)
        self.assertEqual(a["non_hour_aligned_rows"], 0)
        self.assertEqual(a["longest_stale_run_hours"], 1)
        self.assertEqual(a["stale_repeat_pairs"], 0)


class TestGapsAndDuplicates(unittest.TestCase):
    def test_missing_period(self):
        t, r = _series()
        keep = np.ones(100, bool)
        keep[10:15] = False          # 5h gap
        keep[50] = False             # 1h gap
        a = audit_series(t[keep], r[keep], START, START + 100 * H)
        self.assertEqual(a["missing_hours"], 6)
        self.assertEqual(a["longest_gap_hours"], 5)
        self.assertEqual(len(a["missing_periods"]), 2)
        self.assertEqual(a["missing_periods"][0]["start_ms"],
                         START + 10 * H)
        self.assertEqual(a["missing_periods"][0]["hours"], 5)

    def test_duplicates_and_misalignment(self):
        t, r = _series()
        t2 = np.concatenate([t, [t[3], t[3], START + 7 * H + 1000]])
        r2 = np.concatenate([r, [r[3], r[3], 1e-5]])
        a = audit_series(t2, r2, START, START + 100 * H)
        self.assertEqual(a["duplicate_rows"], 2)
        self.assertEqual(a["duplicated_timestamps"], 1)
        self.assertEqual(a["non_hour_aligned_rows"], 1)
        self.assertEqual(a["missing_hours"], 0)

    def test_missing_at_edges(self):
        t, r = _series()
        a = audit_series(t[2:-3], r[2:-3], START, START + 100 * H)
        self.assertEqual(a["missing_hours"], 5)
        self.assertEqual(a["longest_gap_hours"], 3)


class TestStaleZeroExtreme(unittest.TestCase):
    def test_stale_run(self):
        t, r = _series()
        r[20:35] = 1.25e-5           # 15 identical hours
        a = audit_series(t, r, START, START + 100 * H)
        self.assertEqual(a["longest_stale_run_hours"], 15)
        self.assertEqual(a["stale_repeat_pairs"], 14)
        self.assertEqual(a["longest_stale_run_start_ms"],
                         START + 20 * H)
        self.assertAlmostEqual(a["longest_stale_run_rate"], 1.25e-5)

    def test_stale_broken_by_gap(self):
        t, r = _series()
        r[:] = 1.25e-5
        keep = np.ones(100, bool)
        keep[50] = False
        a = audit_series(t[keep], r[keep], START, START + 100 * H)
        self.assertEqual(a["longest_stale_run_hours"], 50)

    def test_zero_and_extremes(self):
        t, r = _series()
        r[0:4] = 0.0
        r[10] = 0.002                # > 0.1%/hr
        r[11] = -0.0015
        r[12] = 0.001                # exactly at bound: not extreme
        a = audit_series(t, r, START, START + 100 * H)
        self.assertEqual(a["zero_rate_hours"], 4)
        self.assertEqual(a["longest_zero_run_hours"], 4)
        self.assertEqual(a["extreme_hours_abs_gt_0p1pct"], 2)
        self.assertAlmostEqual(a["max_rate"], 0.002)
        self.assertAlmostEqual(a["min_rate"], -0.0015)


class TestLongestRun(unittest.TestCase):
    def test_gap_breaks_run(self):
        t = START + np.array([0, 1, 2, 4, 5]) * H
        v = np.zeros(5)
        length, start = longest_run(t, v, lambda x: x == 0.0)
        self.assertEqual(length, 3)
        self.assertEqual(start, START)

    def test_none(self):
        t, r = _series(10)
        length, start = longest_run(t, r, lambda x: x == 0.0)
        self.assertEqual(length, 0)
        self.assertIsNone(start)


if __name__ == "__main__":
    unittest.main()
