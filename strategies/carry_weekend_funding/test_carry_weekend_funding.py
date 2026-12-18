"""Synthetic tests for carry_weekend_funding. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.carry_weekend_funding.weekend import (
    analyze_series, is_weekend)


def week_t():
    # 2026-12-14 is a Monday; 7 days of hourly stamps from 00:00 UTC.
    start = int(pd.Timestamp("2026-12-14", tz="UTC").timestamp() * 1000)
    return start + np.arange(7 * 24) * 3_600_000


class TestWeekend(unittest.TestCase):
    def test_weekend_mask(self):
        wknd = is_weekend(week_t())
        self.assertEqual(int(wknd.sum()), 48)

    def test_uniform_funding_ratio_one(self):
        t = week_t()
        a = analyze_series("X", t, np.full(len(t), 0.0001))
        self.assertAlmostEqual(a["weekend_over_weekday"], 1.0, places=6)
        self.assertAlmostEqual(a["weekday_apr_pct"], 87.6, places=4)

    def test_dead_weekend(self):
        t = week_t()
        r = np.where(is_weekend(t), 0.0, 0.0001)
        a = analyze_series("X", t, r)
        self.assertEqual(a["weekend_apr_pct"], 0.0)
        self.assertEqual(a["weekend_over_weekday"], 0.0)


if __name__ == "__main__":
    unittest.main()
