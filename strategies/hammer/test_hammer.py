"""Hammer / hanging man tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.hammer import indicators, risk, signals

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


def _decline_base(n_bars=60, start=120.0, end=100.0):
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


def _hammer_bar():
    """Hammer on bar 60: o=100, h=100.5, l=89, c=99.5.
    Range 11.5, body 0.5, lower shadow 10.5 (>= 1),
    upper shadow 0.5 (<= 1.15), body bottom 99.5 >=
    89 + 2/3*11.5 = 96.67."""
    return ([100.0], [100.5], [89.0], [99.5])


def _hanging_bar():
    """Hanging man on bar 60: o=100, h=100.5, l=89,
    c=100.5. Same shape as the hammer; the close above
    EMA(50) is what makes it a hanging man."""
    return ([100.0], [100.5], [89.0], [100.5])


class TestHammerIndicators(unittest.TestCase):
    def test_ema50_hand_checked(self):
        # 50 closes at 100, then 110: EMA(50) at bar 50 is
        # 100 + (2/51) * 10 = 100.392...
        c = [100.0] * 50 + [110.0]
        ind = indicators.add_indicators(_mk(c, [x + 5 for x in c], [x - 5 for x in c], c))
        self.assertAlmostEqual(ind["ema50"].iloc[50], 100 + (2.0 / 51.0) * 10.0)
        self.assertTrue(pd.isna(ind["ema50"].iloc[48]))

    def test_atr14_hand_checked_flat(self):
        # Flat h=110, l=100, c=105: every true range is 10, so
        # Wilder ATR(14) is 10.0 from its first valid bar (13).
        c = [105.0] * 70
        ind = indicators.add_indicators(_mk(c, [110.0] * 70, [100.0] * 70, c))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)


class TestHammerSignals(unittest.TestCase):
    def test_hammer_confirms_long(self):
        # Hammer at 60, confirmation bar 61 closes at
        # 101.5, above the hammer high (100.5).
        df = _extend(_decline_base(), *_hammer_bar())
        df = _extend(df, [100.0], [102.0], [99.0], [101.5])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [61])

    def test_hanging_man_confirms_short(self):
        # Hanging man at 60, confirmation bar 61 closes at
        # 88.5, below the hanging-man low (89).
        df = _extend(_rise_base(), *_hanging_bar())
        df = _extend(df, [90.0], [91.0], [88.0], [88.5])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [61])

    def test_no_confirmation_no_entry(self):
        # Confirmation bar closes at 100, below the hammer
        # high (100.5): no long entry.
        df = _extend(_decline_base(), *_hammer_bar())
        df = _extend(df, [100.0], [101.0], [99.0], [100.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_confirmation_at_high_fails(self):
        # Confirmation close exactly at the hammer high
        # (100.5): strict > fails, no entry.
        df = _extend(_decline_base(), *_hammer_bar())
        df = _extend(df, [100.0], [101.0], [99.0], [100.5])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_upper_shadow_too_big_fails(self):
        # Hammer bar with h=103: upper shadow 3 > 0.1 x
        # range (1.4). Confirmation would pass, but the
        # shape fails, so no entry.
        df = _extend(_decline_base(), [100.0], [103.0], [89.0], [99.5])
        df = _extend(df, [100.0], [104.0], [99.0], [103.5])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_lower_shadow_too_short_fails(self):
        # Bar o=100, h=100.5, l=96.5, c=98: body 2, lower
        # shadow 1.5 < 2 x body (4). No entry.
        df = _extend(_decline_base(), [100.0], [100.5], [96.5], [98.0])
        df = _extend(df, [100.0], [102.0], [99.0], [101.5])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_body_not_in_upper_third_fails(self):
        # Range 12 (l=88, h=100), body 3.5 (o=95.5, c=99):
        # lower shadow 7.5 >= 2 x body (7) and upper shadow
        # 1 <= 1.2 pass, but the body bottom (95.5) is below
        # l + 2/3 x range (96): not in the upper third.
        df = _extend(_decline_base(), [95.5], [100.0], [88.0], [99.0])
        df = _extend(df, [100.0], [102.0], [99.0], [101.5])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_uptrend_blocks_hammer_long(self):
        # Same hammer shape on a rising base: the close
        # (99.5) sits above EMA(50) (~92), so it is a
        # hanging man, not a hammer -- no long entry even
        # with upside confirmation.
        df = _extend(_rise_base(), *_hammer_bar())
        df = _extend(df, [100.0], [102.0], [99.0], [101.5])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_exit_needs_no_trend_filter(self):
        # Hammer long at 61, then a hanging-man shape at
        # 62 whose close (101.5) is still BELOW EMA(50)
        # (~107): it must still exit the long on downside
        # confirmation at 63, because exits drop the
        # trend filter. It must NOT be a short entry.
        df = _extend(_decline_base(), *_hammer_bar())
        df = _extend(df, [100.0], [102.0], [99.0], [101.5])
        df = _extend(df, [101.0], [101.5], [90.0], [101.5])
        df = _extend(df, [91.0], [92.0], [89.0], [89.5])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [63])

    def test_shape_alone_fires_no_entry(self):
        # Hammer at 60 with no confirmation bar at all:
        # nothing fires.
        df = _extend(_decline_base(), *_hammer_bar())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))
        self.assertFalse(bool(sig["long_exit"].any()))
        self.assertFalse(bool(sig["short_exit"].any()))


class TestHammerHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        c = [100.0] * 2000
        sig = signals.add_signals(indicators.add_indicators(_mk(c, [x + 5 for x in c], [x - 5 for x in c], c)))
        self.assertFalse(sig["ema50"].iloc[100:].isna().any())
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: body 0, lower shadow 5 >= 0, but the
        # body bottom (100) is below l + 2/3 x range (106.67),
        # so no shape fires.
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_lookahead_truncation(self):
        c = [100.0] * 600
        full = _mk(c, [x + 5 for x in c], [x - 5 for x in c], c)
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
        import strategies.hammer as mod

        self.assertEqual(mod.SPEC.slug, "hammer")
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
