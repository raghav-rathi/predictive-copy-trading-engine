"""Tests for winner_entry_delay (batch 63). No network, no candles."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_entry_delay import delay as dl
from strategies.winner_entry_delay import risk as delay_risk


def _frame(n=10):
    df = pd.DataFrame({
        "t": np.arange(n) * 3_600_000,
        "long_entry": False, "short_entry": False,
        "long_exit": False, "short_exit": False,
    })
    df.loc[2, "long_entry"] = True
    df.loc[5, "short_entry"] = True
    df.loc[7, "long_exit"] = True
    df.loc[9, "short_exit"] = True
    return df


def _book(net, exp, trades):
    return {"net_pnl_usd": net, "expectancy_usd": exp, "trades": trades}


class TestShiftEntrySignals(unittest.TestCase):
    def test_zero_delay_identity(self):
        df = _frame()
        out = dl.shift_entry_signals(df, 0)
        for col in dl.ENTRY_COLS + dl.EXIT_COLS:
            self.assertTrue((out[col] == df[col]).all(), col)

    def test_entries_shift_later(self):
        out = dl.shift_entry_signals(_frame(), 2)
        self.assertEqual(list(np.flatnonzero(out["long_entry"])), [4])
        self.assertEqual(list(np.flatnonzero(out["short_entry"])), [7])

    def test_exits_bit_identical(self):
        df = _frame()
        for k in dl.DELAYS:
            out = dl.shift_entry_signals(df, k)
            for col in dl.EXIT_COLS:
                self.assertTrue((out[col] == df[col]).all(), (k, col))

    def test_no_wraparound_past_end_dropped(self):
        out = dl.shift_entry_signals(_frame(), 4)
        # short_entry at 5 -> 9 survives; nothing wraps to the head.
        self.assertEqual(list(np.flatnonzero(out["short_entry"])), [9])
        self.assertFalse(out["long_entry"].iloc[:6].any())
        out = dl.shift_entry_signals(_frame(), 6)
        self.assertFalse(out["short_entry"].any())  # 5+6 past end

    def test_delay_beyond_length_all_false(self):
        out = dl.shift_entry_signals(_frame(), 10)
        self.assertFalse(out["long_entry"].any())
        self.assertFalse(out["short_entry"].any())

    def test_negative_delay_refused(self):
        with self.assertRaises(ValueError):
            dl.shift_entry_signals(_frame(), -1)

    def test_input_not_mutated_and_nan_filled(self):
        df = _frame()
        df["long_entry"] = df["long_entry"].astype(object)
        df.loc[0, "long_entry"] = np.nan
        out = dl.shift_entry_signals(df, 1)
        self.assertEqual(list(np.flatnonzero(out["long_entry"])), [3])
        self.assertTrue(bool(df.loc[2, "long_entry"]))


class TestRetentionAndGate(unittest.TestCase):
    def test_retention_ratios(self):
        r = dl.retention(_book(600.0, 20.0, 30), _book(1000.0, 25.0, 40))
        self.assertAlmostEqual(r["net_retention"], 0.6)
        self.assertAlmostEqual(r["expectancy_retention"], 0.8)
        self.assertAlmostEqual(r["trade_retention"], 0.75)
        self.assertAlmostEqual(r["net_delta_usd"], -400.0)

    def test_retention_undefined_on_nonpositive_baseline(self):
        r = dl.retention(_book(10.0, 1.0, 10), _book(-100.0, -5.0, 20))
        self.assertIsNone(r["net_retention"])
        self.assertIsNone(r["expectancy_retention"])

    def test_gate_pass_at_exactly_half(self):
        g = dl.evaluate_gate(_book(500.0, 10.0, 50), _book(1000.0, 20.0, 50))
        self.assertTrue(g["passes"])

    def test_gate_fail_below_half(self):
        g = dl.evaluate_gate(_book(499.0, 10.0, 50), _book(1000.0, 20.0, 50))
        self.assertFalse(g["net_retention_ge_50pct"])
        self.assertFalse(g["passes"])

    def test_gate_fail_when_delayed_net_negative(self):
        g = dl.evaluate_gate(_book(-10.0, -1.0, 50), _book(1000.0, 20.0, 50))
        self.assertFalse(g["delayed_net_positive"])
        self.assertFalse(g["passes"])

    def test_gate_fail_when_baseline_nonpositive(self):
        # Retaining a loss is not a pass, even if delayed > baseline.
        g = dl.evaluate_gate(_book(50.0, 1.0, 50), _book(-100.0, -2.0, 50))
        self.assertFalse(g["passes"])


class TestRiskConfigs(unittest.TestCase):
    def test_haircut_is_9bp_round_trip(self):
        for cfg in (delay_risk.RISK_DOWE_HAIRCUT, delay_risk.RISK_HAMMER_HAIRCUT):
            self.assertAlmostEqual(2 * (cfg.fee_rate + cfg.slippage_rate), 0.0009)

    def test_taker_is_11bp_round_trip(self):
        for cfg in (delay_risk.RISK_DOWE_TAKER, delay_risk.RISK_HAMMER_TAKER):
            self.assertAlmostEqual(2 * (cfg.fee_rate + cfg.slippage_rate), 0.0011)

    def test_window_and_delays_fixed(self):
        self.assertEqual(dl.START_MS, 1773525600000)
        self.assertEqual(dl.END_MS, 1797084000000)
        self.assertEqual(dl.DELAYS, (0, 1, 2, 4))
        self.assertEqual(dl.GATE_DELAY, 2)


if __name__ == "__main__":
    unittest.main()
