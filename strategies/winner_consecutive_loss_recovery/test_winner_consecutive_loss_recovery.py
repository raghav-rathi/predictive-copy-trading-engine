"""Synthetic tests for winner_consecutive_loss_recovery.
No cache/network."""

import unittest

import pandas as pd

from strategies.winner_consecutive_loss_recovery.streak_recovery import (
    analyze, losing_streaks, max_drawdown_episode)

H = 3_600_000
T0 = int(pd.Timestamp("2026-06-01", tz="UTC").timestamp() * 1000)


def frame(pnls, step_h=24):
    """Trades exiting step_h apart, in the given order."""
    n = len(pnls)
    return pd.DataFrame({
        "net_pnl": [float(p) for p in pnls],
        "gross_pnl": [float(p) for p in pnls],
        "fees_usd": [0.0] * n,
        "entry_t": [T0 + i * step_h * H - H for i in range(n)],
        "exit_t": [T0 + i * step_h * H for i in range(n)],
        "coin": ["BTC"] * n})


class TestLosingStreaks(unittest.TestCase):
    def test_depth_and_recovery(self):
        # cum: 100, 90,80,70,60,50 (streak 5x-10, depth 50),
        # then 70, 100 -> recovers at 2nd trade after streak.
        s = losing_streaks(frame([100, -10, -10, -10, -10, -10,
                                  20, 30]))
        self.assertEqual(len(s), 1)
        self.assertEqual(s[0]["length_trades"], 5)
        self.assertAlmostEqual(s[0]["depth_usd"], 50.0)
        self.assertAlmostEqual(s[0]["pre_streak_cum_usd"], 100.0)
        self.assertTrue(s[0]["recovered"])
        self.assertEqual(s[0]["recovery_trades_after_streak"], 2)
        self.assertEqual(s[0]["recovery_trades_from_streak_start"], 7)
        self.assertAlmostEqual(s[0]["recovery_days_after_streak"], 2.0)

    def test_short_streak_excluded_and_zero_breaks(self):
        # -1,-1,0,-1,-1,-1: longest run 3 < 5.
        self.assertEqual(
            losing_streaks(frame([-1, -1, 0, -1, -1, -1])), [])
        all_s = losing_streaks(frame([-1, -1, 0, -1, -1, -1]),
                               min_len=1)
        self.assertEqual([x["length_trades"] for x in all_s], [2, 3])

    def test_unrecovered_at_window_end(self):
        s = losing_streaks(frame([100] + [-10] * 6 + [5]))
        self.assertEqual(len(s), 1)
        self.assertFalse(s[0]["recovered"])
        self.assertIsNone(s[0]["recovery_trades_after_streak"])
        # cum end = 45, pre = 100 -> shortfall 55.
        self.assertAlmostEqual(
            s[0]["shortfall_at_window_end_usd"], 55.0)
        self.assertEqual(s[0]["trades_remaining_after_streak"], 1)

    def test_streak_at_start_pre_level_zero(self):
        s = losing_streaks(frame([-10] * 5 + [60]))
        self.assertAlmostEqual(s[0]["pre_streak_cum_usd"], 0.0)
        self.assertTrue(s[0]["recovered"])
        self.assertEqual(s[0]["recovery_trades_after_streak"], 1)

    def test_exit_order_not_input_order(self):
        df = frame([100, -10, -10, -10, -10, -10, 60])
        shuffled = df.iloc[::-1].reset_index(drop=True)
        s = losing_streaks(shuffled)
        self.assertEqual(len(s), 1)
        self.assertEqual(s[0]["start_idx"], 1)
        self.assertTrue(s[0]["recovered"])


class TestMaxDrawdownEpisode(unittest.TestCase):
    def test_peak_trough_recovery(self):
        # cum: 100, 150, 100, 60, 90, 160. Max DD 150->60 = 90,
        # recovery at last trade.
        dd = max_drawdown_episode(frame([100, 50, -50, -40, 30, 70]))
        self.assertAlmostEqual(dd["depth_usd"], 90.0)
        self.assertEqual(dd["peak_idx"], 1)
        self.assertEqual(dd["trough_idx"], 3)
        self.assertTrue(dd["recovered"])
        self.assertEqual(dd["recovery_trades_from_trough"], 2)
        self.assertEqual(dd["recovery_trades_from_peak"], 4)
        self.assertAlmostEqual(dd["recovery_days_from_trough"], 2.0)

    def test_unrecovered_drawdown(self):
        dd = max_drawdown_episode(frame([100, -30, -30, 10]))
        self.assertAlmostEqual(dd["depth_usd"], 60.0)
        self.assertFalse(dd["recovered"])
        self.assertIsNone(dd["recovery_idx"])


def book(streak_recoveries):
    """Padded book: each (streak_len, recovery_trades) block is
    -10 x len then +10 x len spread over recovery_trades wins,
    separated by a +1 trade; padded to >=30 trades with +1s."""
    pnls = [1000.0]
    for length, rec in streak_recoveries:
        pnls += [-10.0] * length
        pnls += [10.0 * length / rec] * rec
        pnls += [1.0]
    while len(pnls) < 40:
        pnls.append(1.0)
    return frame(pnls)


class TestAnalyzeGate(unittest.TestCase):
    def test_fast_recovery_passes(self):
        a = analyze(book([(5, 2), (6, 3), (5, 1)]))
        self.assertEqual(a["n_streaks_ge_min"], 3)
        self.assertEqual(a["n_unrecovered"], 0)
        self.assertAlmostEqual(a["median_recovery_trades"], 2.0)
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_slow_median_fails(self):
        a = analyze(book([(5, 40), (5, 35)]))
        self.assertAlmostEqual(a["median_recovery_trades"], 37.5)
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"],
                         "median recovery too slow")

    def test_unrecovered_fails_even_if_median_fast(self):
        df = book([(5, 1)])
        extra = frame([-10.0] * 5)
        extra["exit_t"] += (len(df) + 1) * 24 * H
        extra["entry_t"] += (len(df) + 1) * 24 * H
        a = analyze(pd.concat([df, extra], ignore_index=True))
        self.assertEqual(a["n_unrecovered"], 1)
        self.assertFalse(a["gate"]["passes"])

    def test_no_qualifying_streak_passes_vacuously(self):
        a = analyze(frame([10.0, -5.0] * 20))
        self.assertEqual(a["n_streaks_ge_min"], 0)
        self.assertIsNone(a["median_recovery_trades"])
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([10.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")


if __name__ == "__main__":
    unittest.main()
