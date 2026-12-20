"""Synthetic tests for winner_equity_curve_correlation. No cache/network."""

import unittest
from datetime import datetime, timedelta, timezone

import pandas as pd

from strategies.winner_equity_curve_correlation.rolling_corr import (
    analyze, daily_pnl)

DAY0 = datetime(2026, 3, 16, 12, tzinfo=timezone.utc)


def frame(dow_pnls, hammer_pnls):
    rows = []
    for slug, pnls in (("day_of_week_effect", dow_pnls),
                       ("hammer", hammer_pnls)):
        for i, p in enumerate(pnls):
            if p is None:
                continue
            t = int((DAY0 + timedelta(days=i)).timestamp() * 1000)
            rows.append({"underlying": slug, "coin": "BTC", "side": "long",
                         "entry_t": t - 3_600_000, "exit_t": t,
                         "net_pnl": float(p), "gross_pnl": float(p),
                         "fees_usd": 0.0})
    return pd.DataFrame(rows)


class TestRollingCorr(unittest.TestCase):
    def test_daily_zero_fill(self):
        d = daily_pnl(frame([10.0, None, 20.0], [None, 5.0, None]))
        self.assertEqual(len(d), 3)
        self.assertEqual(d["hammer"].iloc[0], 0.0)
        self.assertEqual(d["day_of_week_effect"].iloc[1], 0.0)

    def test_identical_series_fails_gate(self):
        pnls = [10.0 if i % 2 else -5.0 for i in range(90)]
        a = analyze(frame(pnls, pnls))
        self.assertAlmostEqual(a["rolling"]["median_rho"], 1.0)
        self.assertAlmostEqual(a["rolling"]["share_rho_gt_05"], 1.0)
        self.assertFalse(a["gate"]["passes"])

    def test_opposite_series_passes(self):
        dow = [10.0 if i % 2 else -5.0 for i in range(90)]
        ham = [-p for p in dow]
        a = analyze(frame(dow, ham))
        self.assertAlmostEqual(a["rolling"]["median_rho"], -1.0)
        self.assertTrue(a["gate"]["passes"])

    def test_alternating_days_low_corr(self):
        # Books realise on disjoint days: zero-fill corr is negative.
        dow = [10.0 if i % 2 == 0 else None for i in range(90)]
        ham = [10.0 if i % 2 == 1 else None for i in range(90)]
        a = analyze(frame(dow, ham))
        self.assertEqual(a["active_days"]["both"], 0)
        self.assertLess(a["full_sample_pearson_calendar_zero_filled"], 0)
        self.assertTrue(a["gate"]["passes"])

    def test_cumulative_contrast_reported(self):
        dow = [10.0 if i % 3 else -2.0 for i in range(90)]
        ham = [8.0 if i % 4 else -3.0 for i in range(90)]
        a = analyze(frame(dow, ham))
        self.assertGreater(a["cumulative_curve_pearson_DO_NOT_USE"], 0.9)

    def test_empty_fails_closed(self):
        a = analyze(frame([], []))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])


if __name__ == "__main__":
    unittest.main()
