"""Three River Bottom tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.three_river_bottom import indicators, risk, signals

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


def _decline(n_bars=20, start=120.0):
    """Declining closes start, start-1, ... (o=c, tight range)."""
    c = [start - i for i in range(n_bars)]
    return _mk(c, [x + 0.5 for x in c], [x - 0.5 for x in c], c)


def _pattern_frame():
    """A completing Three River Bottom on bars 20/21/22.

    Base: bars 0..19 close 120..101 (declining, SMA20[19]
    = 110.5). c1 (bar 20): o=100, c=98, h=100.5, l=95 --
    black body 2 (>= 0.5xATR ~ 1.0), lower shadow 3 (>= body).
    c2 (bar 21): o=98, c=97.5, h=98.5, l=94 -- hammer: body
    0.5 <= 0.35x4.5, lower shadow 3.5 >= 2x body, low 94 < 95.
    c3 (bar 22): o=97.5, c=99.5, h=100, l=97 -- white body 2
    (>= 0.3xATR), close 99.5 > 97.5. c1 close 98 < SMA20[20]
    = 109.4, so the trend filter passes.
    """
    df = _decline()
    extra = _mk(
        [100.0, 98.0, 97.5],
        [100.5, 98.5, 100.0],
        [95.0, 94.0, 97.0],
        [98.0, 97.5, 99.5],
    )
    return pd.concat([df, extra], ignore_index=True)


def _mutate(df, bar, o=None, h=None, l=None, c=None):
    df = df.copy()
    if o is not None:
        df.loc[bar, "o"] = o
    if h is not None:
        df.loc[bar, "h"] = h
    if l is not None:
        df.loc[bar, "l"] = l
    if c is not None:
        df.loc[bar, "c"] = c
    return df


class TestRiverIndicators(unittest.TestCase):
    def test_sma20_hand_checked(self):
        # Closes 100..119 over bars 0..19: SMA20[19] = 109.5.
        c = [100.0 + i for i in range(20)]
        ind = indicators.add_indicators(_mk(c, [x + 0.5 for x in c],
                                             [x - 0.5 for x in c], c))
        self.assertAlmostEqual(ind["sma20"].iloc[19], 109.5)
        self.assertTrue(pd.isna(ind["sma20"].iloc[18]))

    def test_atr14_hand_checked(self):
        # Constant TR 1.5 (closes +1/bar, h=c+0.5, l=c-0.5):
        # Wilder ATR converges to 1.5 (bar 0's TR is 1.0 --
        # no prior close -- so it approaches from below).
        c = [100.0 + i for i in range(60)]
        ind = indicators.add_indicators(_mk(c, [x + 0.5 for x in c],
                                             [x - 0.5 for x in c], c))
        self.assertAlmostEqual(ind["atr14"].iloc[59], 1.5, delta=0.01)
        # Convergence is slow (Wilder alpha 1/14 from a 1.0 seed),
        # so bar 30 is still ~1.45, not 1.5.
        self.assertAlmostEqual(ind["atr14"].iloc[30], 1.4459, places=3)

    def test_pattern_completes(self):
        ind = indicators.add_indicators(_pattern_frame())
        self.assertTrue(ind["river_c1"].iloc[22])
        self.assertTrue(ind["river_c2"].iloc[22])
        self.assertTrue(ind["river_c3"].iloc[22])
        self.assertTrue(ind["in_decline"].iloc[22])
        self.assertTrue(ind["three_river_bottom"].iloc[22])
        # No earlier bar completes.
        self.assertEqual(ind.index[ind["three_river_bottom"]].tolist(), [22])

    def test_c1_body_too_small(self):
        # c1 body 0.5 < 0.5 x ATR (~1.0); shadow still long.
        df = _mutate(_pattern_frame(), 20, c=99.5)
        ind = indicators.add_indicators(df)
        self.assertFalse(ind["river_c1"].iloc[22])
        self.assertFalse(ind["three_river_bottom"].iloc[22])

    def test_c1_lower_shadow_too_short(self):
        # c1 body 2 but lower shadow 1 < body.
        df = _mutate(_pattern_frame(), 20, l=97.0)
        ind = indicators.add_indicators(df)
        self.assertFalse(ind["river_c1"].iloc[22])
        self.assertFalse(ind["three_river_bottom"].iloc[22])

    def test_c1_white_candle_fails(self):
        df = _mutate(_pattern_frame(), 20, o=98.0, c=100.0)
        ind = indicators.add_indicators(df)
        self.assertFalse(ind["river_c1"].iloc[22])
        self.assertFalse(ind["three_river_bottom"].iloc[22])

    def test_c2_not_a_hammer_body_too_large(self):
        # c2 body 2 of range 4.5: 0.44 > 0.35, not a hammer.
        df = _mutate(_pattern_frame(), 21, c=96.0)
        ind = indicators.add_indicators(df)
        self.assertFalse(ind["river_c2"].iloc[22])
        self.assertFalse(ind["three_river_bottom"].iloc[22])

    def test_c2_low_not_below_c1_low(self):
        # c2 low 95.5 >= c1 low 95; hammer shape otherwise kept.
        df = _mutate(_pattern_frame(), 21, l=95.5)
        ind = indicators.add_indicators(df)
        self.assertFalse(ind["river_c2"].iloc[22])
        self.assertFalse(ind["three_river_bottom"].iloc[22])

    def test_c3_red_candle_fails(self):
        # c3 black: o=99.5, c=97.5.
        df = _mutate(_pattern_frame(), 22, o=99.5, c=97.5)
        ind = indicators.add_indicators(df)
        self.assertFalse(ind["river_c3"].iloc[22])
        self.assertFalse(ind["three_river_bottom"].iloc[22])

    def test_c3_close_not_above_c2_close(self):
        # c3 white body 1 (>= 0.3xATR) but close 97.5 == c2 close.
        df = _mutate(_pattern_frame(), 22, o=96.5, c=97.5, h=98.0, l=96.0)
        ind = indicators.add_indicators(df)
        self.assertFalse(ind["river_c3"].iloc[22])
        self.assertFalse(ind["three_river_bottom"].iloc[22])

    def test_c3_body_too_small(self):
        # c3 white body 0.3 < 0.3 x ATR (~0.62).
        df = _mutate(_pattern_frame(), 22, o=97.5, c=97.8, h=98.0, l=97.0)
        ind = indicators.add_indicators(df)
        self.assertFalse(ind["river_c3"].iloc[22])
        self.assertFalse(ind["three_river_bottom"].iloc[22])


class TestRiverSignals(unittest.TestCase):
    def test_long_entry_fires_on_completion(self):
        sig = signals.add_signals(indicators.add_indicators(_pattern_frame()))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [22])

    def test_trend_filter_gates_entry(self):
        # Same three candles, but on a RISING base: closes
        # 80..99, then c1 close 99 > SMA20[20] ~ 90.4. The
        # pattern legs still complete, but in_decline is False
        # and no long_entry fires.
        c = [80.0 + i for i in range(20)]
        df = _mk(c, [x + 0.5 for x in c], [x - 0.5 for x in c], c)
        extra = _mk(
            [101.0, 98.0, 97.5],
            [101.5, 98.5, 100.0],
            [95.0, 94.0, 97.0],
            [99.0, 97.5, 99.5],
        )
        df = pd.concat([df, extra], ignore_index=True)
        ind = indicators.add_indicators(df)
        self.assertTrue(ind["three_river_bottom"].iloc[22])
        self.assertFalse(ind["in_decline"].iloc[22])
        sig = signals.add_signals(ind)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_long_exit_on_sma_cross_below(self):
        # Rising closes 100..124 (bars 0..24), then a bar with
        # close 100: SMA20[25] ~ 114.25, prior close 124 above
        # its SMA -- crossed_below fires at bar 25 only.
        c = [100.0 + i for i in range(25)] + [100.0]
        df = _mk(c, [x + 0.5 for x in c], [x - 0.5 for x in c], c)
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [25])
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_no_exit_while_close_above_sma(self):
        sig = signals.add_signals(indicators.add_indicators(_pattern_frame()))
        # Closes stay below SMA20 through the pattern, but no
        # cross-below event occurs (close was already below).
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [])

    def test_short_signals_always_false(self):
        sig = signals.add_signals(indicators.add_indicators(_pattern_frame()))
        self.assertFalse(sig["short_entry"].any())
        self.assertFalse(sig["short_exit"].any())


class TestRiverHygiene(unittest.TestCase):
    def test_flat_bars_no_pattern(self):
        n = 60
        df = _mk([100.0] * n, [100.0] * n, [100.0] * n, [100.0] * n)
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(sig["three_river_bottom"].any())
        self.assertFalse(sig["long_entry"].any())
        self.assertFalse(sig["long_exit"].any())

    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_pattern_frame()))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_no_lookahead_truncation(self):
        full = _pattern_frame()
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (21, 22):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("sma20", "atr14", "three_river_bottom", "in_decline"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue((pd.isna(av) and pd.isna(bv)) or av == bv, (col, j))
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_decline(5)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)

    def test_registration_imports_cleanly(self):
        import strategies.three_river_bottom as mod

        self.assertEqual(mod.SPEC.slug, "three_river_bottom")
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
