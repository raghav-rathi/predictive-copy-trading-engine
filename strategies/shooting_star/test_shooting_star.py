"""Shooting star / inverted hammer tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.shooting_star import indicators, risk, signals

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
    """Flat bars: h=110, l=100, c=105 -- ATR 10, EMA50 105."""
    return _mk([c] * n_bars, [110.0] * n_bars, [100.0] * n_bars, [c] * n_bars)


def _rally_base(n_bars=60):
    """Climbing closes 100 -> 120: EMA50 lags below the close
    (rally context). Range 10 per bar (h=c+5, l=c-5)."""
    c = list(np.linspace(100.0, 120.0, n_bars))
    return _mk(c, [x + 5 for x in c], [x - 5 for x in c], c)


def _decline_base(n_bars=60):
    """Falling closes 100 -> 80: EMA50 stays above the close
    (decline context). Range 10 per bar."""
    c = list(np.linspace(100.0, 80.0, n_bars))
    return _mk(c, [x + 5 for x in c], [x - 5 for x in c], c)


def _extend(df, o, h, l, c):
    # _mk restarts t at T0; rebuild timestamps so the series
    # stays contiguous and ascending.
    n0 = len(df)
    n = len(c)
    t = (T0 + (n0 + np.arange(n)) * 3_600_000).astype("int64")
    extra = pd.DataFrame(
        {
            "t": t,
            "o": np.asarray(o, dtype=float),
            "h": np.asarray(h, dtype=float),
            "l": np.asarray(l, dtype=float),
            "c": np.asarray(c, dtype=float),
            "v": np.full(n, 100.0),
        }
    )
    return pd.concat([df, extra], ignore_index=True)


def _star_bars():
    """Shooting star on bar 60 (rally base, close ~126 > EMA50):
    o=124, c=126, h=140, l=123.6 -- body 2 in the lower third,
    upper shadow 14 >= 2x body, lower shadow 0.4 <= 0.25x body.
    Confirmation bar 61 closes at 122, below the star low."""
    return (
        [124.0, 125.0],
        [140.0, 126.0],
        [123.6, 121.0],
        [126.0, 122.0],
    )


def _hammer_bars():
    """Inverted hammer on bar 60 (decline base, close ~74 < EMA50):
    o=76, c=74, h=90, l=73.6 -- body 2 in the lower third,
    upper shadow 14 >= 2x body, lower shadow 0.4 <= 0.25x body.
    Confirmation bar 61 closes at 92, above the hammer high."""
    return (
        [76.0, 75.0],
        [90.0, 93.0],
        [73.6, 74.0],
        [74.0, 92.0],
    )


class TestShootingStarIndicators(unittest.TestCase):
    def test_ema50_hand_checked(self):
        # Flat closes at 105: EMA50 is 105 from its first
        # valid bar (49).
        ind = indicators.add_indicators(_flat(70))
        self.assertAlmostEqual(ind["ema50"].iloc[49], 105.0)
        self.assertAlmostEqual(ind["ema50"].iloc[69], 105.0)
        self.assertTrue(pd.isna(ind["ema50"].iloc[48]))

    def test_atr14_hand_checked_flat(self):
        ind = indicators.add_indicators(_flat(70))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)

    def test_ema_lags_in_rally(self):
        ind = indicators.add_indicators(_rally_base())
        # Close 120 at bar 59, EMA50 still well below it.
        self.assertLess(ind["ema50"].iloc[59], 118.0)
        self.assertGreater(ind["ema50"].iloc[59], 100.0)


class TestShootingStarSignals(unittest.TestCase):
    def test_shooting_star_confirms_short(self):
        df = _extend(_rally_base(), *_star_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [61])
        self.assertFalse(bool(sig["long_entry"].any()))
        # Short level is the star high, frozen at pattern bar.
        self.assertAlmostEqual(sig["shooting_star_short_level"].iloc[60], 140.0)

    def test_no_confirmation_no_entry(self):
        # Confirmation bar closes at 124.5, above the star low
        # (123.6): no short.
        df = _extend(
            _rally_base(),
            [124.0, 125.0],
            [140.0, 126.0],
            [123.6, 124.0],
            [126.0, 124.5],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["short_entry"].any()))
        self.assertFalse(bool(sig["long_entry"].any()))

    def test_inverted_hammer_confirms_long(self):
        df = _extend(_decline_base(), *_hammer_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])
        self.assertFalse(bool(sig["short_entry"].any()))
        self.assertAlmostEqual(sig["shooting_star_long_level"].iloc[60], 73.6)

    def test_upper_shadow_too_short_fails(self):
        # Upper shadow 3 < 2 x body (2 x 2 = 4).
        df = _extend(
            _rally_base(),
            [124.0, 125.0],
            [129.0, 126.0],
            [123.6, 121.0],
            [126.0, 122.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_body_not_in_lower_third_fails(self):
        # Body sits in the upper third: o=136, c=138, h=140,
        # l=123.6 (body_mid 137 > l + range/3 = 129.1).
        df = _extend(
            _rally_base(),
            [136.0, 125.0],
            [140.0, 126.0],
            [123.6, 121.0],
            [138.0, 122.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_lower_shadow_too_long_fails(self):
        # Lower shadow 2.0 > 0.25 x body (0.5).
        df = _extend(
            _rally_base(),
            [124.0, 125.0],
            [140.0, 126.0],
            [122.0, 121.0],
            [126.0, 122.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_star_in_decline_is_not_a_short(self):
        # Star-shaped candle at ~70, close 71 well below EMA50
        # (~88 on the decline base): a shooting star needs a
        # rally, so no short even with confirmation below the
        # star low (68.6).
        df = _extend(
            _decline_base(),
            [69.0, 70.0],
            [85.0, 71.0],
            [68.6, 68.0],
            [71.0, 68.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_hammer_in_rally_is_not_a_long(self):
        # Hammer-shaped candle at ~130, close 124 well above
        # EMA50 (~112 on the rally base): an inverted hammer
        # needs a decline, so no long even with confirmation
        # above the hammer high (140).
        df = _extend(
            _rally_base(),
            [126.0, 125.0],
            [140.0, 141.0],
            [123.6, 124.0],
            [124.0, 141.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["long_entry"].any()))

    def test_short_exit_on_close_above_star_high(self):
        df = _extend(_rally_base(), *_star_bars())
        # Closes 130 (below star high 140), then 141 (above it).
        df = _extend(df, [130.0, 130.0], [131.0, 142.0], [129.0, 130.0], [130.0, 141.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [63])

    def test_long_exit_on_close_below_hammer_low(self):
        df = _extend(_decline_base(), *_hammer_bars())
        # Closes 80 (above hammer low 73.6), then 72 (below it).
        df = _extend(df, [80.0, 80.0], [81.0, 81.0], [79.0, 71.0], [80.0, 72.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [63])

    def test_no_exit_while_inside_pattern_range(self):
        df = _extend(_rally_base(), *_star_bars())
        df = _extend(df, [130.0, 130.0], [131.0, 131.0], [129.0, 129.0], [130.0, 130.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [])


class TestShootingStarHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["ema50"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: body 0, so no pattern ever fires.
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_lookahead_truncation(self):
        full = _flat(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("ema50", "atr14"):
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
        df = _flat(70)
        df.loc[40, "c"] = np.nan
        sig = signals.add_signals(indicators.add_indicators(df))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.shooting_star as mod

        self.assertEqual(mod.SPEC.slug, "shooting_star")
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
