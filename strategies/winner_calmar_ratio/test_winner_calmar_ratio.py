"""Synthetic tests for winner_calmar_ratio. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_calmar_ratio import risk as R
from strategies.winner_calmar_ratio.calmar import analyze, daily_pnl

DAY = 86_400_000
START = 1773525600000


def frame(pnls, day_offsets):
    n = len(pnls)
    return pd.DataFrame({
        "net_pnl": pnls, "gross_pnl": pnls, "fees_usd": [0.0] * n,
        "entry_t": [START + d * DAY for d in day_offsets],
        "exit_t": [START + d * DAY + 3_600_000 for d in day_offsets],
        "coin": ["BTC"] * n})


class TestDailyPnl(unittest.TestCase):
    def test_zero_filled_buckets(self):
        daily = daily_pnl(frame([], []))
        # 2026-03-14 .. 2026-12-27 UTC inclusive = 289 buckets.
        self.assertEqual(len(daily), 289)
        self.assertTrue((daily == 0).all())

    def test_buckets_by_exit_day(self):
        daily = daily_pnl(frame([100.0, 50.0, -30.0], [0, 0, 5]))
        self.assertEqual(daily[0], 150.0)
        self.assertEqual(daily[5], -30.0)
        self.assertEqual(daily.sum(), 120.0)


class TestAnalyze(unittest.TestCase):
    def test_known_drawdown_and_calmar(self):
        # +6000 on day 10, -3000 on day 20 (30 trades): peak
        # 36000, trough 33000, maxDD 3000 = 8.333% of peak;
        # net 3000 on 30k over 287.667d -> ann 12.69%.
        a = analyze(frame([400.0] * 15 + [-200.0] * 15,
                          [10] * 15 + [20] * 15))
        self.assertEqual(a["capital_usd"], 30000.0)
        self.assertAlmostEqual(a["window_days"], 287.6666667, places=6)
        self.assertAlmostEqual(a["total_net_usd"], 3000.0)
        self.assertAlmostEqual(a["max_drawdown_usd"], 3000.0)
        self.assertAlmostEqual(a["max_drawdown_pct"], 3000 / 36000)
        ann = 0.1 * 365 / a["window_days"]
        self.assertAlmostEqual(a["annualized_return"], ann)
        self.assertAlmostEqual(a["calmar"], ann / (3000 / 36000))
        self.assertAlmostEqual(a["sterling_style"],
                               ann / (3000 / 36000 + 0.10))
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertGreater(a["underwater_share"], 0)
        self.assertLess(a["underwater_share"], 1)

    def test_zero_drawdown_calmar_none_fails_closed(self):
        a = analyze(frame([100.0] * 40, [10] * 40))
        self.assertEqual(a["max_drawdown_pct"], 0.0)
        self.assertIsNone(a["calmar"])
        self.assertFalse(a["gate"]["passes"])

    def test_losing_book_fails(self):
        a = analyze(frame([-200.0] * 15 + [100.0] * 15,
                          [10] * 15 + [20] * 15))
        self.assertLess(a["calmar"], R.GATE_MIN_CALMAR)
        self.assertFalse(a["gate"]["passes"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([400.0] * 5 + [-200.0] * 5,
                          [10] * 5 + [20] * 5))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_final_equity(self):
        a = analyze(frame([400.0] * 15 + [-200.0] * 15,
                          [10] * 15 + [20] * 15))
        self.assertAlmostEqual(a["final_equity_usd"], 33000.0)
        self.assertEqual(a["daily_buckets"], 289)
        self.assertEqual(a["days_with_closes"], 2)


if __name__ == "__main__":
    unittest.main()
