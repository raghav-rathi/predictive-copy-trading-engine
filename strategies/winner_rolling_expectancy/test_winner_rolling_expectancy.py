"""Unit tests for winner_rolling_expectancy (synthetic, no network)."""
import unittest

import pandas as pd

from strategies.winner_rolling_expectancy.rolling_expectancy import (
    analyze, rolling_windows)

H = 3_600_000


def _trades(nets, shuffle=False):
    """Trades exiting hourly in list order; gross = net + 10 fee."""
    df = pd.DataFrame([{
        "underlying": "hammer", "coin": "BTC", "side": "long",
        "entry_t": i * H, "exit_t": (i + 1) * H,
        "exit_reason": "signal",
        "net_pnl": net, "gross_pnl": net + 10.0, "fees_usd": 10.0,
    } for i, net in enumerate(nets)])
    if shuffle:
        df = df.iloc[::-1].reset_index(drop=True)
    return df


class TestRollingExpectancy(unittest.TestCase):
    def test_window_count_and_step(self):
        wins = rolling_windows(_trades([10.0] * 125))
        # starts 0,10,...,60 -> 7 windows; tail of 5 dropped
        self.assertEqual(len(wins), 7)
        self.assertEqual([w["start_trade"] for w in wins],
                         [0, 10, 20, 30, 40, 50, 60])
        self.assertEqual(wins[-1]["end_trade_exclusive"], 120)
        self.assertTrue(all(w["trades"] == 60 for w in wins))

    def test_window_metrics(self):
        nets = [100.0, -50.0] * 30  # 60 trades, net +1500
        w = rolling_windows(_trades(nets))[0]
        self.assertAlmostEqual(w["net_pnl_usd"], 1500.0)
        self.assertAlmostEqual(w["expectancy_usd"], 25.0)
        self.assertAlmostEqual(w["profit_factor"], 2.0)  # 3000/1500
        self.assertAlmostEqual(w["win_rate"], 0.5)
        self.assertTrue(w["positive"])

    def test_sorted_by_exit_time_not_input_order(self):
        nets = [100.0] * 60 + [-100.0] * 60
        a = analyze(_trades(nets, shuffle=True))
        self.assertAlmostEqual(a["first_window"]["expectancy_usd"], 100.0)
        self.assertAlmostEqual(a["last_window"]["expectancy_usd"], -100.0)

    def test_gate_passes_persistent_positive(self):
        a = analyze(_trades([10.0] * 200))
        self.assertTrue(a["gate"]["passes"])
        self.assertAlmostEqual(a["frac_positive_windows"], 1.0)
        self.assertEqual(a["longest_negative_run"], 0)

    def test_gate_fails_decayed_final_window(self):
        # Positive early, negative late: final window kills the gate
        # even though most windows are positive.
        nets = [100.0] * 150 + [-100.0] * 60
        a = analyze(_trades(nets))
        self.assertLess(a["last_window"]["expectancy_usd"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_gate_fails_low_positive_fraction(self):
        nets = [-100.0] * 120 + [100.0] * 80
        a = analyze(_trades(nets))
        self.assertGreater(a["last_window"]["expectancy_usd"], 0)
        self.assertLess(a["frac_positive_windows"], 0.80)
        self.assertFalse(a["gate"]["passes"])

    def test_longest_negative_run(self):
        # 60 losers then 140 winners: windows starting 0..? expectancy
        # turns positive once winners outnumber losers in-window:
        # start s has (60-s) losers, (s) winners for s<=60 -> positive
        # when s>30, so starts 0,10,20,30 are non-positive (s=30: 0).
        nets = [-100.0] * 60 + [100.0] * 140
        a = analyze(_trades(nets))
        self.assertEqual(a["longest_negative_run"], 4)
        self.assertAlmostEqual(
            a["windows"][3]["expectancy_usd"], 0.0)
        self.assertFalse(a["windows"][3]["positive"])

    def test_insufficient_trades_fails_closed(self):
        a = analyze(_trades([10.0] * 59))
        self.assertEqual(a["windows_total"], 0)
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("fewer than 60", a["gate"]["reason"])
        empty = analyze(_trades([10.0]).iloc[0:0])
        self.assertFalse(empty["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
