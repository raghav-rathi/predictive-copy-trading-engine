"""Outside Bar tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.outside_bar import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _mk(o, h, l, c):
    n = len(c)
    t = (T0 + np.arange(n) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {
            "t": t,
            "o": np.asarray(o, dtype=float),
            "h": np.asarray(h, dtype=float),
            "l": np.asarray(l, dtype=float),
            "c": np.asarray(c, dtype=float),
            "v": np.full(n, 100.0),
        }
    )


def _flat(n_bars=70, c=105.0):
    """Flat bars: h=110, l=100, c=105 -- ATR 10, range 10."""
    return _mk([c] * n_bars, [110.0] * n_bars, [100.0] * n_bars, [c] * n_bars)


def _base(n_bars=60, c=100.0):
    """Flat base: h=c+5, l=c-5, range 10, EMA50 100."""
    return _mk([c] * n_bars, [c + 5.0] * n_bars, [c - 5.0] * n_bars, [c] * n_bars)


def _extend(df, o, h, l, c):
    return pd.concat([df, _mk(o, h, l, c)], ignore_index=True)


def _mother_bar():
    """The canonical mother bar at index 60: prior bar h=105,
    l=95; mother h=108, l=92, range 16 >= 1.3 x median
    range 10 (= 13)."""
    return [100.0], [108.0], [92.0], [96.0]


class TestOutsideBarIndicators(unittest.TestCase):
    def test_atr14_hand_checked_flat(self):
        ind = indicators.add_indicators(_flat(70))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)

    def test_ema50_hand_checked_flat(self):
        ind = indicators.add_indicators(_base(60))
        self.assertAlmostEqual(ind["ema50"].iloc[59], 100.0)

    def test_med_range20_prior_bars_only(self):
        # Median range of the prior 20 bars is 10; the mother
        # bar's own range (16) must not enter its own test.
        ind = indicators.add_indicators(_extend(_base(), *_mother_bar()))
        self.assertAlmostEqual(ind["med_range20"].iloc[60], 10.0)
        self.assertTrue(pd.isna(ind["med_range20"].iloc[18]))


class TestOutsideBarSignals(unittest.TestCase):
    def test_long_breakout(self):
        df = _extend(_base(), *_mother_bar())
        df = _extend(df, [96.0], [110.0], [96.0], [109.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])
        self.assertAlmostEqual(sig["ob_high"].iloc[60], 108.0)
        self.assertAlmostEqual(sig["ob_low"].iloc[60], 92.0)
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_short_breakout(self):
        df = _extend(_base(), *_mother_bar())
        df = _extend(df, [96.0], [97.0], [89.0], [90.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_no_breakout_no_entry(self):
        # Close 107 stays inside the mother bar (92-108).
        df = _extend(_base(), *_mother_bar())
        df = _extend(df, [96.0], [108.0], [96.0], [107.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_range_too_small_fails(self):
        # Engulfs (106 > 105, 94 < 95) but range 12 < 13.
        df = _extend(_base(), [100.0], [106.0], [94.0], [96.0])
        df = _extend(df, [96.0], [110.0], [96.0], [109.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        self.assertTrue(pd.isna(sig["ob_high"].iloc[61]))

    def test_not_engulfing_fails(self):
        # High engulfs (108 > 105) but low 96 does not go below
        # the prior low 95: not an outside bar.
        df = _extend(_base(), [100.0], [108.0], [96.0], [96.0])
        df = _extend(df, [96.0], [110.0], [96.0], [109.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_ema_filter_blocks_long(self):
        # Steep decline 160 -> 100 over 60 bars: EMA50 sits
        # near ~124, well above the 109 breakout close, so the
        # long is blocked even though price clears the mother
        # high (108).
        c = np.linspace(160, 100, 60)
        df = _mk(c, c + 5, c - 5, c)
        df = _extend(df, *_mother_bar())
        df = _extend(df, [96.0], [110.0], [96.0], [109.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertGreater(sig["ema50"].iloc[61], 109.0)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_ema_filter_blocks_short(self):
        # Steep rally 40 -> 100 over 60 bars: EMA50 sits near
        # ~76, well below the 90 breakdown close, so the short
        # is blocked even though price clears the mother low.
        c = np.linspace(40, 100, 60)
        df = _mk(c, c + 5, c - 5, c)
        df = _extend(df, *_mother_bar())
        df = _extend(df, [96.0], [97.0], [89.0], [90.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertLess(sig["ema50"].iloc[61], 90.0)
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_newer_mother_bar_replaces_levels(self):
        # A second outside bar at 61 (h=112, l=90) replaces the
        # first mother bar: a close at 109 no longer breaks
        # out, but a close at 113 does.
        df = _extend(_base(), *_mother_bar())
        df = _extend(df, [96.0], [112.0], [90.0], [100.0])
        df = _extend(df, [100.0], [110.0], [100.0], [109.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        self.assertAlmostEqual(sig["ob_high"].iloc[62], 112.0)
        df = _extend(df, [109.0], [114.0], [109.0], [113.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [63])

    def test_long_exit_on_failed_breakout(self):
        df = _extend(_base(), *_mother_bar())
        df = _extend(df, [96.0], [110.0], [96.0], [109.0])
        df = _extend(df, [109.0], [110.0], [90.0], [91.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [62])

    def test_short_exit_on_failed_breakout(self):
        df = _extend(_base(), *_mother_bar())
        df = _extend(df, [96.0], [97.0], [89.0], [90.0])
        df = _extend(df, [90.0], [110.0], [90.0], [109.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [62])

    def test_entry_and_own_side_exit_never_same_bar(self):
        # A close above the mother high and below the mother
        # low is impossible, so long_entry and long_exit (and
        # the short pair) never coincide.
        df = _extend(_base(), *_mother_bar())
        df = _extend(df, [96.0], [110.0], [96.0], [109.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool((sig["long_entry"] & sig["long_exit"]).any()))
        self.assertFalse(bool((sig["short_entry"] & sig["short_exit"]).any()))


class TestOutsideBarHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["ema50"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: no outside bars (range 10, no engulf).
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_lookahead_truncation(self):
        full = _flat(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("atr14", "ema50", "med_range20"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_no_lookahead_truncation_with_mother_bar(self):
        full = _extend(_base(), *_mother_bar())
        full = _extend(full, [96.0], [110.0], [96.0], [109.0])
        sig_full = signals.add_signals(indicators.add_indicators(full))
        for j in (60, 61):
            sig_tr = signals.add_signals(
                indicators.add_indicators(full.iloc[: j + 1])
            )
            for col in ("long_entry", "short_entry", "long_exit", "short_exit",
                        "ob_high", "ob_low"):
                a, b = sig_full[col].iloc[j], sig_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(a) and pd.isna(b)) or a == b, (col, j)
                )

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(5)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)

    def test_nan_bars_no_crash(self):
        # A NaN close mid-series must not poison the signals.
        df = _flat(70)
        df.loc[40, "c"] = np.nan
        sig = signals.add_signals(indicators.add_indicators(df))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.outside_bar as mod

        self.assertEqual(mod.SPEC.slug, "outside_bar")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 120)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs)
        self.assertTrue(risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 60)


if __name__ == "__main__":
    unittest.main()
