"""Bullish piercing line tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.piercing_line import indicators, risk, signals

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
    l=c-5, v=100. True range 10 on every bar, so
    ATR(14) sits near 10."""
    c = np.linspace(start, end, n_bars)
    return _mk(c, c + 5, c - 5, c)


def _extend(df, o, h, l, c, v=None):
    return pd.concat([df, _mk(o, h, l, c, v)], ignore_index=True)


def _piercing_prior():
    """Prior bar 60: o=100, h=101, l=88, c=90.
    Range 13, body 10 >= 0.5 x 13, red, range 13 >=
    0.5 x ATR(14) (~10). Body midpoint 95."""
    return ([100.0], [101.0], [88.0], [90.0])


def _piercing_current():
    """Current bar 61: o=87 (< prior low 88), h=96,
    l=86, c=96 (> midpoint 95, > open 87)."""
    return ([87.0], [96.0], [86.0], [96.0])


def _sig(df):
    return signals.add_signals(indicators.add_indicators(df))


class TestPiercingLineIndicators(unittest.TestCase):
    def test_atr14_hand_checked_flat(self):
        # Flat h=110, l=100, c=105: every true range is 10, so
        # Wilder ATR(14) is 10.0 from its first valid bar (13).
        c = [105.0] * 70
        ind = indicators.add_indicators(_mk(c, [110.0] * 70, [100.0] * 70, c))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)
        self.assertTrue(pd.isna(ind["atr14"].iloc[12]))


class TestPiercingLineSignals(unittest.TestCase):
    def test_piercing_line_fires_long(self):
        df = _extend(_decline_base(), *_piercing_prior())
        df = _extend(df, *_piercing_current())
        sig = _sig(df)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])

    def test_open_not_below_prior_low_fails(self):
        # Current open 88.5, not below the prior low (88):
        # no gap down, no entry.
        df = _extend(_decline_base(), *_piercing_prior())
        df = _extend(df, [88.5], [96.0], [86.0], [96.0])
        sig = _sig(df)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_open_exactly_at_prior_low_fails(self):
        # Strict <: open exactly at the prior low (88) is
        # not a gap down.
        df = _extend(_decline_base(), *_piercing_prior())
        df = _extend(df, [88.0], [96.0], [86.0], [96.0])
        sig = _sig(df)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_close_not_above_midpoint_fails(self):
        # Current close 94.5, below the prior body
        # midpoint (95): no pierce.
        df = _extend(_decline_base(), *_piercing_prior())
        df = _extend(df, [87.0], [96.0], [86.0], [94.5])
        sig = _sig(df)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_close_exactly_at_midpoint_fails(self):
        # Strict >: close exactly at the midpoint (95)
        # does not pierce.
        df = _extend(_decline_base(), *_piercing_prior())
        df = _extend(df, [87.0], [96.0], [86.0], [95.0])
        sig = _sig(df)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_current_bar_red_fails(self):
        # Current bar closes below its open (87 -> 86.5)
        # even though it is above the midpoint: not a
        # piercing line.
        df = _extend(_decline_base(), *_piercing_prior())
        df = _extend(df, [87.0], [96.0], [86.0], [86.5])
        sig = _sig(df)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_prior_body_too_small_fails(self):
        # Prior bar o=100, h=101, l=88, c=96: body 4 <
        # 0.5 x range (6.5). Not a long red body.
        df = _extend(_decline_base(), [100.0], [101.0], [88.0], [96.0])
        df = _extend(df, *_piercing_current())
        sig = _sig(df)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_prior_body_exactly_half_range_counts(self):
        # Prior bar o=100, h=101, l=88, c=93.5: body 6.5
        # == 0.5 x range (13). Boundary counts (>=).
        # Midpoint is 96.75, so the current bar must close
        # above it: use c=97.
        df = _extend(_decline_base(), [100.0], [101.0], [88.0], [93.5])
        df = _extend(df, [87.0], [98.0], [86.0], [97.0])
        sig = _sig(df)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])

    def test_prior_bar_green_fails(self):
        # Prior bar o=90, h=101, l=88, c=100: green, so
        # not a piercing-line first bar even though the
        # current bar gaps down and reclaims.
        df = _extend(_decline_base(), [90.0], [101.0], [88.0], [100.0])
        df = _extend(df, *_piercing_current())
        sig = _sig(df)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_prior_range_too_small_vs_atr_fails(self):
        # Prior bar o=100, h=101, l=98, c=97: body 3 >=
        # 0.5 x range (1.5) and red, but range 3 < 0.5 x
        # ATR(14) (~10). Too small a move to count.
        df = _extend(_decline_base(), [100.0], [101.0], [98.0], [97.0])
        df = _extend(df, [96.0], [99.0], [95.0], [98.5])
        sig = _sig(df)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_prior_bar_alone_fires_nothing(self):
        # Piercing prior bar with no current bar: the
        # pattern needs two bars.
        df = _extend(_decline_base(), *_piercing_prior())
        sig = _sig(df)
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_never_shorts_and_never_signal_exits(self):
        df = _extend(_decline_base(), *_piercing_prior())
        df = _extend(df, *_piercing_current())
        sig = _sig(df)
        self.assertFalse(bool(sig["short_entry"].any()))
        self.assertFalse(bool(sig["long_exit"].any()))
        self.assertFalse(bool(sig["short_exit"].any()))


class TestPiercingLineHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        c = [100.0] * 2000
        sig = _sig(_mk(c, [x + 5 for x in c], [x - 5 for x in c], c))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: every bar has body 0, so no long red
        # body exists and nothing fires.
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_lookahead_truncation(self):
        c = [100.0] * 600
        full = _mk(c, [x + 5 for x in c], [x - 5 for x in c], c)
        ind_full = indicators.add_indicators(full)
        sig_full = _sig(full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            av, bv = ind_full["atr14"].iloc[j], ind_tr["atr14"].iloc[j]
            self.assertTrue(
                (pd.isna(av) and pd.isna(bv)) or av == bv, ("atr14", j)
            )
            sig_tr = _sig(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        c = [100.0] * 5
        sig = _sig(_mk(c, [x + 5 for x in c], [x - 5 for x in c], c))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)

    def test_nan_bars_no_crash(self):
        c = [100.0] * 70
        df = _mk(c, [x + 5 for x in c], [x - 5 for x in c], c)
        df.loc[40, "c"] = np.nan
        sig = _sig(df)
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.piercing_line as mod

        self.assertEqual(mod.SPEC.slug, "piercing_line")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 1.5)
        self.assertIsNone(risk.RISK.trail_atr_mult)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 24)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs)
        self.assertFalse(risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 60)


if __name__ == "__main__":
    unittest.main()
