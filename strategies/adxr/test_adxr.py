"""ADXR tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies import base as B
from strategies.adxr import indicators, risk, signals

T0 = 1700000000000  # 2023-11-14 22:13 UTC (arbitrary)


def _mk_df(c):
    """OHLCV frame from a close series (h/l = +/-0.3 around o/c)."""
    c = np.asarray(c, dtype=float)
    n = len(c)
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + 0.3
    l = np.minimum(o, c) - 0.3
    t = (T0 + np.arange(n) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {"t": t, "o": o, "h": h, "l": l, "c": c, "v": np.full(n, 100.0)}
    )


def _trend_df(n_bars=300):
    """Trend segments: up, down, up (0.4-0.5/bar), split in thirds."""
    third = n_bars // 3
    c = np.empty(n_bars)
    c[:third] = 100 + 0.4 * np.arange(third)
    c[third:2 * third] = 100 + 0.4 * third - 0.4 * np.arange(third)
    c[2 * third:] = 100 + 0.5 * np.arange(n_bars - 2 * third)
    return _mk_df(c)


def _pullback_df():
    """Up 100, brief 20-bar dip, up 180. DI crosses at 110 (down) and 126 (up)."""
    c = np.empty(300)
    c[:100] = 100 + 0.4 * np.arange(100)
    c[100:120] = 140 - 0.4 * np.arange(20)
    c[120:] = 132 + 0.5 * np.arange(180)
    return _mk_df(c)


def _gate_frame():
    """Hand-built indicator frame with two +DI crosses and two -DI crosses.

    plus_di crosses above minus_di at bars 5 and 9; minus_di crosses
    above plus_di at bars 7 and 12. adxr_rising is False at bars 5
    and 12, True at bars 7 and 9 -- so the gate blocks the crosses
    at 5 and 12 and allows the ones at 7 and 9.
    """
    n = 14
    return pd.DataFrame(
        {
            "t": (T0 + np.arange(n) * 3_600_000).astype("int64"),
            "o": np.full(n, 100.0),
            "h": np.full(n, 100.3),
            "l": np.full(n, 99.7),
            "c": np.full(n, 100.0),
            "v": np.full(n, 100.0),
            "adx": np.full(n, 30.0),
            "plus_di": [10, 10, 10, 10, 10, 30, 30, 10, 10, 30, 30, 30, 10, 10],
            "minus_di": [20, 20, 20, 20, 20, 15, 15, 20, 20, 15, 15, 15, 30, 30],
            "adxr": np.full(n, 30.0),
            "adxr_rising": [False, False, False, False, False, False,
                            True, True, False, True, True, True, False, False],
            "atr14": np.full(n, 1.0),
        }
    )


class TestAdxr(unittest.TestCase):
    def test_adxr_formula_shift_alignment(self):
        ind = indicators.add_indicators(_trend_df())
        adx = ind["adx"]
        expected = (adx + adx.shift(14)) / 2
        both = ind["adxr"].notna() & expected.notna()
        self.assertTrue(both.any())
        pd.testing.assert_series_equal(
            ind.loc[both, "adxr"], expected[both], check_names=False
        )
        # ADX is first valid at bar 26 (Wilder smoothing needs 14
        # valid DM/TR rows, and DM is NaN on bar 0); ADXR needs the
        # ADX value 14 bars earlier, so it is first valid at bar 40.
        self.assertEqual(int(ind["adx"].first_valid_index()), 26)
        self.assertEqual(int(ind["adxr"].first_valid_index()), 40)
        self.assertTrue(ind["adxr"].iloc[:40].isna().all())
        self.assertTrue(ind["adxr"].iloc[40:].notna().all())
        # WARMUP covers ADXR validity exactly: no trade can fire
        # before ADXR exists.
        self.assertLessEqual(int(ind["adxr"].first_valid_index()), risk.WARMUP)

    def test_adxr_rising_column_matches_diff(self):
        ind = indicators.add_indicators(_trend_df())
        expected = ind["adxr"] > ind["adxr"].shift(1)
        pd.testing.assert_series_equal(
            ind["adxr_rising"], expected, check_names=False
        )

    def test_adxr_high_on_sustained_trend(self):
        ind = indicators.add_indicators(_trend_df())
        # Clean 0.4/bar uptrend: ADX saturates near 100.
        self.assertGreater(float(ind["adx"].iloc[90]), 50.0)
        self.assertGreater(float(ind["adxr"].iloc[90]), 50.0)

    def test_adxr_falls_on_flat(self):
        c = np.concatenate(
            [np.linspace(100, 160, 100), 160 + 0.05 * np.sin(np.arange(150) * 0.7)]
        )
        ind = indicators.add_indicators(_mk_df(c))
        # Trend ends at bar 99 with ADXR ~100; 150 bars of tiny
        # wiggle collapse trend strength to the low teens.
        self.assertGreater(float(ind["adxr"].iloc[99]), 90.0)
        self.assertLess(float(ind["adxr"].iloc[-1]), 25.0)
        self.assertLess(float(ind["adx"].iloc[-1]), 25.0)

    def test_gate_blocks_cross_when_adxr_not_rising(self):
        sig = signals.add_signals(_gate_frame())
        # +DI cross at bar 5, -DI cross at bar 12, both with a
        # flat/falling ADXR: no entry either way.
        self.assertFalse(bool(sig["long_entry"].iloc[5]))
        self.assertFalse(bool(sig["short_entry"].iloc[12]))

    def test_gate_allows_cross_when_adxr_rising(self):
        sig = signals.add_signals(_gate_frame())
        # -DI cross at bar 7 and +DI cross at bar 9, both with a
        # rising ADXR: both entries fire.
        self.assertTrue(bool(sig["short_entry"].iloc[7]))
        self.assertTrue(bool(sig["long_entry"].iloc[9]))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [9])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [7])

    def test_gate_off_variant_enters_without_rising(self):
        sig = signals.add_signals(_gate_frame(), adxr_gate=False)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [5, 9])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [7, 12])

    def test_exit_on_opposite_di_cross(self):
        sig = signals.add_signals(_gate_frame())
        # Exits are NOT gated on ADXR: a -DI cross exits a long
        # (bars 7, 12) and a +DI cross exits a short (bars 5, 9),
        # regardless of the ADXR direction on that bar.
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [7, 12])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [5, 9])

    def test_cross_on_clean_reversal_is_blocked(self):
        # On a clean V-shaped reversal the DI cross fires while
        # ADX is dipping through the flip, so ADXR is falling
        # and the gate blocks the entry -- the documented
        # strictness of this system on synthetic data.
        ind = indicators.add_indicators(_pullback_df())
        sig = signals.add_signals(ind)
        cross_up = B.crossed_above(ind["plus_di"], ind["minus_di"])
        cross_dn = B.crossed_above(ind["minus_di"], ind["plus_di"])
        self.assertEqual(sig.index[cross_dn].tolist(), [110])
        self.assertEqual(sig.index[cross_up].tolist(), [126])
        self.assertFalse(bool(sig["short_entry"].iloc[110]))
        self.assertFalse(bool(sig["long_entry"].iloc[126]))
        self.assertFalse(bool(ind["adxr_rising"].iloc[110]))
        self.assertFalse(bool(ind["adxr_rising"].iloc[126]))

    def test_entries_imply_cross_and_rising_on_price_series(self):
        ind = indicators.add_indicators(_trend_df())
        sig = signals.add_signals(ind)
        cross_up = B.crossed_above(ind["plus_di"], ind["minus_di"])
        cross_dn = B.crossed_above(ind["minus_di"], ind["plus_di"])
        rising = ind["adxr_rising"].fillna(False)
        # Non-vacuity: the trend series produces DI crosses (at 110
        # and 209); the gate blocks both, so no entry fires here --
        # see test_cross_on_clean_reversal_is_blocked.
        self.assertGreater(int((cross_up | cross_dn).sum()), 0)
        # Invariant: every entry is a cross on a rising-ADXR bar.
        self.assertTrue((~sig["long_entry"] | (cross_up & rising)).all())
        self.assertTrue((~sig["short_entry"] | (cross_dn & rising)).all())
        self.assertTrue((~sig["long_exit"] | cross_dn).all())
        self.assertTrue((~sig["short_exit"] | cross_up).all())

    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_trend_df(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["adxr"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_no_lookahead_truncation(self):
        full = _trend_df(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (150, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("adx", "plus_di", "minus_di", "adxr", "adxr_rising", "atr14"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals(
            indicators.add_indicators(_mk_df(np.linspace(100, 105, 5)))
        )
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_registration_imports_cleanly(self):
        import strategies.adxr as mod

        self.assertEqual(mod.SPEC.slug, "adxr")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})
        self.assertIn("Wilder", mod.SPEC.source_name)
        self.assertTrue(mod.SPEC.source_url.startswith("https://"))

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
        self.assertEqual(risk.WARMUP, 40)


if __name__ == "__main__":
    unittest.main()
