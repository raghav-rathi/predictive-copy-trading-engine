"""Stick Sandwich tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.stick_sandwich import indicators, risk, signals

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
    """Flat declining-regime base: h=c+5, l=c-5, ATR ~10."""
    return _mk([c] * n_bars, [c + 5.0] * n_bars, [c - 5.0] * n_bars, [c] * n_bars)


def _extend(df, o, h, l, c):
    return pd.concat([df, _mk(o, h, l, c)], ignore_index=True)


def _pattern_bars():
    """The canonical completing pattern (bars 60, 61, 62):
    c1 black 100->90 (body 10), c2 white 90->97 (above the
    95 midpoint), c3 black 97->90.2 (matches c1's 90)."""
    return (
        [100.0, 90.0, 97.0],
        [101.0, 98.0, 98.0],
        [89.0, 89.0, 89.0],
        [90.0, 97.0, 90.2],
    )


class TestStickSandwichIndicators(unittest.TestCase):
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


class TestStickSandwichSignals(unittest.TestCase):
    def test_pattern_completes(self):
        df = _extend(_base(), *_pattern_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [62])
        # Support is the matched c1 close, frozen at completion.
        self.assertTrue(pd.isna(sig["stick_sandwich_support"].iloc[61]))
        self.assertAlmostEqual(sig["stick_sandwich_support"].iloc[62], 90.0)

    def test_c2_below_midpoint_fails(self):
        # c2 closes at 94, below c1's body midpoint (100+90)/2=95.
        # Every other leg passes; no entry.
        df = _extend(
            _base(),
            [100.0, 90.0, 94.0],
            [101.0, 95.0, 95.0],
            [89.0, 89.0, 89.0],
            [90.0, 94.0, 90.2],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_c3_match_off_fails(self):
        # c3 closes at 88: |88 - 90| = 2 > 0.1 x ATR (~1.0).
        df = _extend(
            _base(),
            [100.0, 90.0, 97.0],
            [101.0, 98.0, 98.0],
            [89.0, 89.0, 87.0],
            [90.0, 97.0, 88.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_c1_body_too_small_fails(self):
        # c1 body is 4 (100->96) < 0.5 x ATR (~4.5); the c2
        # leg (99 > midpoint 98) and the match leg (0.2) pass.
        df = _extend(
            _base(),
            [100.0, 96.0, 99.0],
            [101.0, 100.0, 100.0],
            [95.0, 95.0, 95.0],
            [96.0, 99.0, 96.2],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_c3_not_black_fails(self):
        # c3 is white (89.5 -> 90.2) although its close matches
        # c1's close within tolerance; no entry.
        df = _extend(
            _base(),
            [100.0, 90.0, 89.5],
            [101.0, 98.0, 98.0],
            [89.0, 89.0, 89.0],
            [90.0, 97.0, 90.2],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_decline_filter_blocks_uptrend(self):
        # Every pattern leg passes (body 10, c2 107 > midpoint
        # 105, match 0.3) but the close (100.3) sits above
        # SMA20 (~91.9): no entry.
        df = _extend(
            _base(60, c=90.0),
            [110.0, 100.0, 107.0],
            [111.0, 108.0, 108.0],
            [99.0, 99.0, 99.0],
            [100.0, 107.0, 100.3],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_exit_on_support_break(self):
        df = _extend(_base(), *_pattern_bars())
        # Closes 91 (holds above support 90), then 89 (breaks it).
        df = _extend(df, [91.0, 91.0], [92.0, 92.0], [90.0, 88.0], [91.0, 89.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [62])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [64])
        self.assertAlmostEqual(sig["stick_sandwich_support"].iloc[64], 90.0)

    def test_no_exit_while_above_support(self):
        df = _extend(_base(), *_pattern_bars())
        df = _extend(df, [91.0, 91.0], [92.0, 92.0], [90.0, 90.0], [91.0, 92.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [])

    def test_shorts_all_false(self):
        df = _extend(_base(), *_pattern_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["short_entry"].any()))
        self.assertFalse(bool(sig["short_exit"].any()))


class TestStickSandwichHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["sma20"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: close == SMA20, so no decline and no pattern.
        self.assertFalse(bool(sig["long_entry"].any()))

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
        import strategies.stick_sandwich as mod

        self.assertEqual(mod.SPEC.slug, "stick_sandwich")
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
        self.assertFalse(risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 60)


if __name__ == "__main__":
    unittest.main()
