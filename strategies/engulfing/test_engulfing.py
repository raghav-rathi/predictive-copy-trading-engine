"""Engulfing tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.engulfing import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _mk(o, h, l, c, v=None):
    n = len(c)
    t = (T0 + np.arange(n) * 3_600_000).astype("int64")
    if v is None:
        v = np.full(n, 100.0)
    return pd.DataFrame(
        {
            "t": t,
            "o": np.asarray(o, dtype=float),
            "h": np.asarray(h, dtype=float),
            "l": np.asarray(l, dtype=float),
            "c": np.asarray(c, dtype=float),
            "v": np.asarray(v, dtype=float),
        }
    )


def _trend_base(n_bars=60, start=120.0, end=100.0):
    """Declining base: closes linspace(start, end); h=c+5,
    l=c-5, v=100. EMA(50) lags above the close (~108 at
    bar 59 for the 120->100 decline)."""
    c = np.linspace(start, end, n_bars)
    return _mk(c, c + 5, c - 5, c)


def _rise_base(n_bars=60, start=80.0, end=100.0):
    """Rising base: closes linspace(start, end). EMA(50)
    lags below the close (~92 at bar 59)."""
    c = np.linspace(start, end, n_bars)
    return _mk(c, c + 5, c - 5, c)


def _extend(df, o, h, l, c, v=None):
    return pd.concat([df, _mk(o, h, l, c, v)], ignore_index=True)


def _bullish_bars(v_green=150.0):
    """Canonical bullish engulfing (bars 60, 61):
    red 100->98, green 97.5->101 (engulfs, body 3.5 > 2)."""
    return (
        [100.0, 97.5],
        [101.0, 102.0],
        [97.0, 97.0],
        [98.0, 101.0],
        [100.0, v_green],
    )


def _bearish_bars(v_red=150.0):
    """Canonical bearish engulfing (bars 60, 61):
    green 100->102, red 102.5->99 (engulfs, body 3.5 > 2)."""
    return (
        [100.0, 102.5],
        [103.0, 103.0],
        [99.0, 98.0],
        [102.0, 99.0],
        [100.0, v_red],
    )


class TestEngulfingIndicators(unittest.TestCase):
    def test_ema50_hand_checked(self):
        # 50 closes at 100, then 110: EMA(50) at bar 50 is
        # 100 + (2/51) * 10 = 100.392...
        c = [100.0] * 50 + [110.0]
        ind = indicators.add_indicators(_mk(c, [x + 5 for x in c], [x - 5 for x in c], c))
        self.assertAlmostEqual(ind["ema50"].iloc[50], 100 + (2.0 / 51.0) * 10.0)
        self.assertTrue(pd.isna(ind["ema50"].iloc[48]))

    def test_vol_avg20_is_prior_bar(self):
        # v jumps to 200 at bar 20; vol_avg20 at bar 20 is
        # still the prior-20 average (100), at bar 21 it is
        # (19*100 + 200) / 20 = 105.
        v = [100.0] * 20 + [200.0] * 5
        c = [100.0] * 25
        ind = indicators.add_indicators(_mk(c, [x + 5 for x in c], [x - 5 for x in c], c, v))
        self.assertAlmostEqual(ind["vol_avg20"].iloc[20], 100.0)
        self.assertAlmostEqual(ind["vol_avg20"].iloc[21], 105.0)


class TestEngulfingSignals(unittest.TestCase):
    def test_bullish_completes(self):
        df = _extend(_trend_base(), *_bullish_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [61])

    def test_bearish_completes(self):
        df = _extend(_rise_base(), *_bearish_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [61])

    def test_volume_filter_blocks(self):
        # Engulfing-bar volume 110 < 1.2 x 100: shape is
        # perfect, but no entry on either side.
        df = _extend(_trend_base(), *_bullish_bars(v_green=110.0))
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        df = _extend(_rise_base(), *_bearish_bars(v_red=110.0))
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_green_close_below_red_open_fails(self):
        # Green closes at 99.5, below the red open (100):
        # not a full engulf.
        df = _extend(
            _trend_base(),
            [100.0, 97.5], [101.0, 102.0], [97.0, 97.0],
            [98.0, 99.5], [100.0, 150.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_equal_body_fails(self):
        # Green o=98, c=100 engulfs red 100->98 exactly,
        # but body 2 is NOT > body 1 (2): strict > fails.
        df = _extend(
            _trend_base(),
            [100.0, 98.0], [101.0, 102.0], [97.0, 97.0],
            [98.0, 100.0], [100.0, 150.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_uptrend_blocks_bullish(self):
        # Perfect bullish shape on a rising base: the
        # close (101) sits above EMA(50) (~92): no long.
        df = _extend(_rise_base(), *_bullish_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_downtrend_blocks_bearish(self):
        # Perfect bearish shape on a declining base: the
        # close (99) sits below EMA(50) (~107): no short.
        df = _extend(_trend_base(), *_bearish_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_exit_needs_no_trend_filter(self):
        # Bullish entry at 61, then a bearish shape at
        # 62/63 whose close (100) is still BELOW EMA(50)
        # (~106): it must still exit the long, because
        # exits drop the trend filter.
        df = _extend(_trend_base(), *_bullish_bars())
        df = _extend(
            df,
            [101.0, 103.5], [104.0, 104.0], [100.0, 99.0],
            [103.0, 100.0], [100.0, 150.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [63])


class TestEngulfingHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        c = [100.0] * 2000
        sig = signals.add_signals(indicators.add_indicators(_mk(c, [x + 5 for x in c], [x - 5 for x in c], c)))
        self.assertFalse(sig["ema50"].iloc[100:].isna().any())
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["vol_avg20"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: no engulfing shape at all.
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_lookahead_truncation(self):
        c = [100.0] * 600
        full = _mk(c, [x + 5 for x in c], [x - 5 for x in c], c)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("ema50", "atr14", "vol_avg20"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        c = [100.0] * 5
        sig = signals.add_signals(indicators.add_indicators(_mk(c, [x + 5 for x in c], [x - 5 for x in c], c)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)

    def test_nan_bars_no_crash(self):
        c = [100.0] * 70
        df = _mk(c, [x + 5 for x in c], [x - 5 for x in c], c)
        df.loc[40, "c"] = np.nan
        sig = signals.add_signals(indicators.add_indicators(df))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.engulfing as mod

        self.assertEqual(mod.SPEC.slug, "engulfing")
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
