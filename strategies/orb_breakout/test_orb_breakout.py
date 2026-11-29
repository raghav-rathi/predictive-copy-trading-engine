"""Toby Crabel opening-range breakout tests. Network-free, synthetic data only.

Base series: flat 100 with h=101 / l=99 on every bar, so each
UTC day's opening range is or_high=101 / or_low=99 from the
04:00 bar on, and the Stretch is 1.0 (body min(1,1) on every
bar) once 10 prior bars exist. Bars are hourly from
2023-11-15 00:00 UTC, so bar 24k is 00:00 of day k. Entries
can only fire from day 1 on (bar 28+): the Stretch needs 10
prior bars, which day 0's 04:00 bar does not have.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.orb_breakout import indicators, risk, signals

T0 = 1700006400000  # 2023-11-15 00:00 UTC


def _df(o, h, l, c, v=None):
    o = np.asarray(o, float)
    h = np.asarray(h, float)
    l = np.asarray(l, float)
    c = np.asarray(c, float)
    n = len(c)
    if v is None:
        v = np.full(n, 100.0)
    t = (T0 + np.arange(n) * 3_600_000).astype("int64")
    return pd.DataFrame({"t": t, "o": o, "h": h, "l": l, "c": c, "v": v})


def _df_from_c(c, spread=0.2):
    c = np.asarray(c, float)
    n = len(c)
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + spread
    l = np.minimum(o, c) - spread
    return _df(o, h, l, c)


def _rand_df(n=400, seed=11):
    rng = np.random.default_rng(seed)
    c = 100.0 + np.cumsum(rng.normal(0, 1.0, n))
    return _df_from_c(c)


def _flat_days(n_days=3, close=100.0, spread=1.0):
    """Flat series: every day's opening range is 101 / 99."""
    n = n_days * 24
    c = np.full(n, close)
    o = c.copy()
    h = c + spread
    l = c - spread
    v = np.full(n, 100.0)
    return o, h, l, c, v


class TestOrbBreakout(unittest.TestCase):
    def test_or_range_computed(self):
        ind = indicators.add_indicators(_df(*_flat_days(2)))
        # NaN on the range bars (00:00-03:00), filled from 04:00.
        self.assertTrue(np.isnan(ind["or_high"].iloc[3]))
        self.assertTrue(np.isnan(ind["or_low"].iloc[3]))
        self.assertAlmostEqual(float(ind["or_high"].iloc[4]), 101.0, places=6)
        self.assertAlmostEqual(float(ind["or_low"].iloc[4]), 99.0, places=6)
        self.assertAlmostEqual(float(ind["or_high"].iloc[23]), 101.0, places=6)
        # Day 1 starts over: NaN at bar 27 (03:00), filled at 28 (04:00).
        self.assertTrue(np.isnan(ind["or_high"].iloc[27]))
        self.assertAlmostEqual(float(ind["or_high"].iloc[28]), 101.0, places=6)
        self.assertTrue(bool(ind["new_day"].iloc[0]))
        self.assertFalse(bool(ind["new_day"].iloc[1]))
        self.assertTrue(bool(ind["new_day"].iloc[24]))

    def test_stretch_hand_checked(self):
        # Bodies min(H-O, O-L) = 1..12 on bars 0..11. Stretch at
        # bar 10 = mean of bodies on bars 0..9 = 5.5 (the current
        # bar's body, 11, is excluded); at bar 11 = mean of
        # bars 1..10 = 6.5. NaN before 10 prior bars exist.
        b = np.arange(1, 13, dtype=float)
        df = _df(np.full(12, 100.0), 100.0 + b, 100.0 - b, np.full(12, 100.0))
        ind = indicators.add_indicators(df)
        self.assertTrue(np.isnan(ind["stretch"].iloc[9]))
        self.assertAlmostEqual(float(ind["stretch"].iloc[10]), 5.5, places=6)
        self.assertAlmostEqual(float(ind["stretch"].iloc[11]), 6.5, places=6)

    def test_no_entries_on_flat_series(self):
        sig = signals.add_signals(indicators.add_indicators(_df(*_flat_days(3))))
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))
        self.assertFalse(bool(sig["or_break_up"].any()))
        self.assertFalse(bool(sig["or_break_down"].any()))

    def test_long_entry_on_0400_breakout(self):
        # Bar 28 (04:00, day 1): close 102 above or_high 101,
        # range 2.5 >= Stretch 1.0 -> LONG.
        o, h, l, c, v = _flat_days(3)
        o[28], h[28], l[28], c[28] = 100.0, 102.5, 100.0, 102.0
        sig = signals.add_signals(indicators.add_indicators(_df(o, h, l, c, v)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [28])
        self.assertEqual(sig.index[sig["or_break_up"]].tolist(), [28])
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_short_entry_mirror(self):
        # Bar 28: close 98 below or_low 99, range 2.5 >=
        # Stretch 1.0 -> SHORT.
        o, h, l, c, v = _flat_days(3)
        o[28], h[28], l[28], c[28] = 100.0, 100.0, 97.5, 98.0
        sig = signals.add_signals(indicators.add_indicators(_df(o, h, l, c, v)))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [28])
        self.assertEqual(sig.index[sig["or_break_down"]].tolist(), [28])
        self.assertFalse(bool(sig["long_entry"].any()))

    def test_no_entry_on_small_range_breakout_bar(self):
        # Bar 28 closes 102 above or_high 101, but its range
        # is 0.4 < Stretch 1.0: the volatility filter blocks it.
        # The break level is still flagged (diagnostic column).
        o, h, l, c, v = _flat_days(3)
        o[28], h[28], l[28], c[28] = 101.6, 102.2, 101.6, 102.0
        sig = signals.add_signals(indicators.add_indicators(_df(o, h, l, c, v)))
        self.assertEqual(sig.index[sig["or_break_up"]].tolist(), [28])
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))
        # Without the Stretch filter the same bar enters.
        sig_nf = signals.add_signals(
            indicators.add_indicators(_df(o, h, l, c, v)), stretch_filter=False
        )
        self.assertEqual(sig_nf.index[sig_nf["long_entry"]].tolist(), [28])

    def test_no_entry_after_window_closes(self):
        # The only breakout bar is bar 33 (09:00) -- one bar
        # past the 04:00-08:00 entry window: no entry.
        o, h, l, c, v = _flat_days(3)
        o[33], h[33], l[33], c[33] = 100.0, 102.5, 100.0, 102.0
        sig = signals.add_signals(indicators.add_indicators(_df(o, h, l, c, v)))
        self.assertEqual(sig.index[sig["or_break_up"]].tolist(), [33])
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_entry_at_window_edge_0800(self):
        # Bar 32 (08:00) is the last bar of the window: a
        # qualifying breakout there still enters.
        o, h, l, c, v = _flat_days(3)
        o[32], h[32], l[32], c[32] = 100.0, 102.5, 100.0, 102.0
        sig = signals.add_signals(indicators.add_indicators(_df(o, h, l, c, v)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [32])

    def test_one_entry_per_day_per_side(self):
        # Bars 28 and 29 both qualify long; only the first
        # (28) enters. A second long the same day is blocked
        # even while the first trade is still open.
        o, h, l, c, v = _flat_days(3)
        o[28], h[28], l[28], c[28] = 100.0, 102.5, 100.0, 102.0
        o[29], h[29], l[29], c[29] = 102.0, 103.5, 102.0, 103.0
        sig = signals.add_signals(indicators.add_indicators(_df(o, h, l, c, v)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [28])

    def test_long_exit_on_close_below_or_low(self):
        # Long at 28; bar 29 closes 98 below or_low 99 ->
        # failed breakout, exit. Bar 29 also qualifies as a
        # short breakout (in window, range 5 >= Stretch).
        o, h, l, c, v = _flat_days(3)
        o[28], h[28], l[28], c[28] = 100.0, 102.5, 100.0, 102.0
        o[29], h[29], l[29], c[29] = 102.0, 102.5, 97.5, 98.0
        sig = signals.add_signals(indicators.add_indicators(_df(o, h, l, c, v)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [28])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [29])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [29])

    def test_short_exit_on_close_above_or_high(self):
        # Short at 28; bar 29 closes 102 above or_high 101 ->
        # failed breakout, exit (and a fresh long entry).
        o, h, l, c, v = _flat_days(3)
        o[28], h[28], l[28], c[28] = 100.0, 100.0, 97.5, 98.0
        o[29], h[29], l[29], c[29] = 98.0, 102.5, 98.0, 102.0
        sig = signals.add_signals(indicators.add_indicators(_df(o, h, l, c, v)))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [28])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [29])
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [29])

    def test_long_exit_on_next_day_range_completion(self):
        # Long at 28 (day 1); bars 29-47 hold 102 (no exit:
        # close stays above or_low 99); day 2's 04:00 bar
        # (52) completes the new range -> exit, even though
        # the close (100) is inside the new range.
        o, h, l, c, v = _flat_days(3)
        o[28], h[28], l[28], c[28] = 100.0, 102.5, 100.0, 102.0
        for i in range(29, 48):
            o[i], h[i], l[i], c[i] = 102.0, 102.5, 100.0, 102.0
        sig = signals.add_signals(indicators.add_indicators(_df(o, h, l, c, v)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [28])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [52])
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_rand_df(800, seed=5)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit",
                    "new_day", "or_break_up", "or_break_down"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # or_high/or_low are NaN by design on the 00:00-03:00
        # bars, but filled on every bar from 04:00 on.
        flat = signals.add_signals(indicators.add_indicators(_df(*_flat_days(2))))
        self.assertTrue(flat["or_high"].iloc[0:4].isna().all())
        self.assertFalse(flat["or_high"].iloc[4:24].isna().any())
        self.assertFalse(flat["or_low"].iloc[4:24].isna().any())

    def test_no_same_bar_both_entries_random(self):
        sig = signals.add_signals(indicators.add_indicators(_rand_df(800, seed=5)))
        self.assertFalse(bool((sig["long_entry"] & sig["short_entry"]).any()))

    def test_no_lookahead_truncation(self):
        full = _rand_df(300)
        ind_full = indicators.add_indicators(full)
        for j in (200, 260):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("or_high", "or_low", "stretch", "new_day"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_full = signals.add_signals(ind_full)
            sig_tr = signals.add_signals(ind_tr)
            for col in ("or_break_up", "or_break_down", "long_entry",
                        "short_entry", "long_exit", "short_exit"):
                av, bv = sig_full[col].iloc[j], sig_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_df_from_c([100.0, 101.0, 100.5])))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.orb_breakout as mod

        self.assertEqual(mod.SPEC.slug, "orb_breakout")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.atr_window, 14)
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 24)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs and risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 30)


if __name__ == "__main__":
    unittest.main()
