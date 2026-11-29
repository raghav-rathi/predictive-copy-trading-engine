"""Murrey Math octave-grid tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.murrey import indicators, risk, signals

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
    """Flat bars: h=110, l=100, c=105 -- octave 100..110, 4/8=105."""
    return _mk([c] * n_bars, [110.0] * n_bars, [100.0] * n_bars, [c] * n_bars)


def _extend(df, o, h, l, c):
    return pd.concat([df, _mk(o, h, l, c)], ignore_index=True)


class TestMurreyLevels(unittest.TestCase):
    def test_levels_hand_checked_on_varying_series(self):
        # Bars 0..63: h = 100..163, l = 90, c = 95..126.5.
        # Frame at bar 64 covers bars 0..63 (lagged one bar):
        # H64=163, L64=90, step=73/8=9.125, 4/8=126.5.
        n = 65
        h = [100 + i for i in range(64)] + [200.0]
        l = [90.0] * 64 + [90.0]
        c = [95 + 0.5 * i for i in range(64)] + [150.0]
        ind = indicators.add_indicators(_mk([95.0] * n, h, l, c))
        r = ind.iloc[64]
        self.assertAlmostEqual(r["murrey_0_8"], 90.0)
        self.assertAlmostEqual(r["murrey_8_8"], 163.0)
        self.assertAlmostEqual(r["murrey_4_8"], 126.5)
        self.assertAlmostEqual(r["murrey_step"], 9.125)
        self.assertAlmostEqual(r["murrey_h64"], 163.0)
        self.assertAlmostEqual(r["murrey_l64"], 90.0)

    def test_extended_levels_are_two_steps_out(self):
        ind = indicators.add_indicators(_flat(70))
        r = ind.iloc[64]
        # Flat octave 100..110, step 1.25: -2/8 = 97.5, +2/8 = 112.5.
        self.assertAlmostEqual(r["murrey_m2_8"], 97.5)
        self.assertAlmostEqual(r["murrey_p2_8"], 112.5)

    def test_step_is_range_over_eight(self):
        ind = indicators.add_indicators(_flat(70))
        self.assertTrue(
            np.allclose(
                ind["murrey_step"].iloc[64:],
                (ind["murrey_h64"] - ind["murrey_l64"]).iloc[64:] / 8.0,
            )
        )
        # 4/8 is the midpoint of the frame.
        self.assertTrue(
            np.allclose(
                ind["murrey_4_8"].iloc[64:],
                (ind["murrey_h64"] + ind["murrey_l64"]).iloc[64:] / 2.0,
            )
        )

    def test_levels_first_valid_at_bar_64(self):
        ind = indicators.add_indicators(_flat(70))
        self.assertTrue(pd.isna(ind["murrey_0_8"].iloc[63]))
        self.assertFalse(pd.isna(ind["murrey_0_8"].iloc[64]))
        self.assertFalse(pd.isna(ind["murrey_8_8"].iloc[64]))


class TestMurreySignals(unittest.TestCase):
    def test_long_entry_fires_on_rejection(self):
        df = _flat(70)
        # Bar 70 probes below the octave bottom (c=99 < 0/8=100);
        # bar 71 closes back above (c=101).
        df = _extend(df, [105.0, 99.0], [106.0, 108.0], [98.0, 100.0], [99.0, 101.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [71])

    def test_no_long_entry_on_plain_touch_from_above(self):
        df = _flat(70)
        # Closes dip to 101 -- near the 0/8 level but never below it.
        df = _extend(df, [105.0, 101.0], [110.0, 110.0], [100.5, 101.0], [101.0, 103.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_short_entry_fires_on_rejection(self):
        df = _flat(70)
        # Bar 70 probes above the octave top (c=111 > 8/8=110);
        # bar 71 closes back below (c=109).
        df = _extend(df, [105.0, 111.0], [112.0, 112.0], [104.0, 100.0], [111.0, 109.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [71])

    def test_no_short_entry_on_plain_touch_from_below(self):
        df = _flat(70)
        # Closes rise to 109 -- near the 8/8 level but never above it.
        df = _extend(df, [105.0, 109.0], [110.0, 110.0], [100.0, 100.0], [109.0, 107.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_long_exit_at_magnet_cross(self):
        df = _flat(70)
        # Entry at 71 (rejection), then closes 104 / 107: the 4/8
        # level is 104 after the probe low enters the frame, so the
        # cross above fires at bar 73.
        df = _extend(
            df,
            [105.0, 99.0, 101.0, 104.0],
            [106.0, 108.0, 110.0, 110.0],
            [98.0, 100.0, 100.0, 102.0],
            [99.0, 101.0, 104.0, 107.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [71])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [73])

    def test_short_exit_at_magnet_cross(self):
        df = _flat(70)
        # Entry at 71 (rejection), then closes 106 / 103: the 4/8
        # level is 106 after the probe high enters the frame, so
        # the cross below fires at bar 73.
        df = _extend(
            df,
            [105.0, 111.0, 109.0, 106.0],
            [112.0, 112.0, 110.0, 108.0],
            [104.0, 100.0, 100.0, 100.0],
            [111.0, 109.0, 106.0, 103.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [71])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [73])


class TestMurreyHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_no_lookahead_truncation(self):
        full = _flat(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("murrey_0_8", "murrey_4_8", "murrey_8_8", "atr14"):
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

    def test_registration_imports_cleanly(self):
        import strategies.murrey as mod

        self.assertEqual(mod.SPEC.slug, "murrey")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 48)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs and risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 70)


if __name__ == "__main__":
    unittest.main()
