"""Upside-Gap Two Crows tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.two_crows import indicators, risk, signals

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
    """Flat bars: h=110, l=100, c=105 -- ATR 10, SMA20 105."""
    return _mk([c] * n_bars, [110.0] * n_bars, [100.0] * n_bars, [c] * n_bars)


def _base(n_bars=60, c=100.0):
    """Flat uptrend-regime base: h=c+5, l=c-5, ATR ~10."""
    return _mk([c] * n_bars, [c + 5.0] * n_bars, [c - 5.0] * n_bars, [c] * n_bars)


def _extend(df, o, h, l, c):
    return pd.concat([df, _mk(o, h, l, c)], ignore_index=True)


def _pattern_bars():
    """The canonical completing pattern (bars 60, 61, 62):
    c1 white 100->110 (body 10), c2 black 112->111 (opens
    above c1's 110 close, holds above it), c3 black
    111.5->109 (opens inside c2's 111..112 body, closes
    below c2's close and below c1's close)."""
    return (
        [100.0, 112.0, 111.5],
        [111.0, 113.0, 112.0],
        [99.0, 110.0, 108.0],
        [110.0, 111.0, 109.0],
    )


class TestTwoCrowsIndicators(unittest.TestCase):
    def test_sma20_hand_checked(self):
        # 20 closes at 100, then 110: SMA20 at bar 20 is
        # (19*100 + 110) / 20 = 100.5.
        c = [100.0] * 20 + [110.0]
        ind = indicators.add_indicators(_mk(c, [x + 5 for x in c], [x - 5 for x in c], c))
        self.assertAlmostEqual(ind["sma20"].iloc[20], 100.5)
        self.assertTrue(pd.isna(ind["sma20"].iloc[18]))

    def test_atr14_hand_checked_flat(self):
        # Flat h=110, l=100, c=105: every true range is 10, so
        # Wilder ATR(14) is 10.0 from its first valid bar (13).
        ind = indicators.add_indicators(_flat(70))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)


class TestTwoCrowsSignals(unittest.TestCase):
    def test_pattern_completes(self):
        df = _extend(_base(), *_pattern_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [62])

    def test_c2_open_not_above_c1_close_fails(self):
        # c2 opens at 109, below c1's close of 110: no gap, and
        # its close (108.5) cannot hold above c1's close either.
        df = _extend(
            _base(),
            [100.0, 109.0, 108.75],
            [111.0, 110.0, 109.0],
            [99.0, 108.0, 108.0],
            [110.0, 108.5, 108.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_c2_close_below_c1_close_fails(self):
        # c2 opens above c1's close (112 > 110) but closes at
        # 109.5, below c1's close: it does not hold above c1.
        df = _extend(
            _base(),
            [100.0, 112.0, 111.0],
            [111.0, 113.0, 112.0],
            [99.0, 109.0, 108.0],
            [110.0, 109.5, 109.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_c3_close_above_c2_close_fails(self):
        # c3 closes at 111.2, above c2's close of 111: it does
        # not close back below c2.
        df = _extend(
            _base(),
            [100.0, 112.0, 111.8],
            [111.0, 113.0, 112.0],
            [99.0, 110.0, 110.0],
            [110.0, 111.0, 111.2],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_c1_body_too_small_fails(self):
        # c1 body is 5 (100->105) < 0.6 x ATR (~5.3); the gap,
        # hold, inside-open and close legs all pass.
        df = _extend(
            _base(),
            [100.0, 107.0, 106.5],
            [106.0, 108.0, 107.0],
            [99.0, 104.0, 104.0],
            [105.0, 106.0, 104.5],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_c3_open_outside_c2_body_fails(self):
        # c3 opens at 113, above c2's open of 112: outside c2's
        # body. Every other leg passes.
        df = _extend(
            _base(),
            [100.0, 112.0, 113.0],
            [111.0, 113.0, 114.0],
            [99.0, 110.0, 108.0],
            [110.0, 111.0, 109.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_uptrend_filter_blocks_downtrend(self):
        # Every pattern leg passes (body 10, gap 122 > 120,
        # hold 121 > 120, inside open 121.5, close 119 < 121
        # and <= 120) but the close (119) sits below SMA20
        # (120): no entry.
        df = _extend(
            _base(60, c=120.0),
            [110.0, 122.0, 121.5],
            [121.0, 123.0, 122.0],
            [109.0, 120.0, 118.0],
            [120.0, 121.0, 119.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_exit_on_sma_cross(self):
        df = _extend(_base(), *_pattern_bars())
        # Closes dip below SMA20 (95, 96 vs ~101) then cross
        # back above it at bar 65 (110 vs ~96.6).
        df = _extend(
            df,
            [109.0, 95.0, 96.0],
            [110.0, 97.0, 111.0],
            [94.0, 94.0, 95.0],
            [95.0, 96.0, 110.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [62])
        # Bar 60 also crosses above SMA20 (c1's 110 close
        # vs SMA ~100.5); the exit column fires on any cross,
        # the harness only applies it while short.
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [60, 65])

    def test_no_exit_while_below_sma(self):
        df = _extend(_base(), *_pattern_bars())
        df = _extend(df, [109.0, 95.0], [110.0, 97.0], [94.0, 94.0], [95.0, 96.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        # Only the bar-60 cross from the pattern's first
        # candle; no exit while the close stays below SMA20.
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [60])

    def test_longs_all_false(self):
        df = _extend(_base(), *_pattern_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["long_exit"].any()))


class TestTwoCrowsHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["sma20"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: close == SMA20, so no uptrend and no pattern.
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_lookahead_truncation(self):
        full = _flat(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("sma20", "atr14"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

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
        import strategies.two_crows as mod

        self.assertEqual(mod.SPEC.slug, "two_crows")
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
        self.assertFalse(risk.RISK.allow_longs)
        self.assertTrue(risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 60)


if __name__ == "__main__":
    unittest.main()
