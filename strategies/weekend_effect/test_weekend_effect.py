"""Weekend-effect tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.weekend_effect import indicators, risk, signals

T0 = 1700179200000  # 2023-11-17 00:00 UTC (a Friday)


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


def _friday_base(n_bars=20, start=100.0, end=105.0):
    """Friday 00:00 -> 19:00 bars (indices 0..19): closes
    linspace(start, end); h=c+0.5, l=c-0.5 (1.0 range, so
    the 2xATR filter does not bind: ATR(14) is ~1)."""
    c = np.linspace(start, end, n_bars)
    return _mk(c, c + 0.5, c - 0.5, c)


def _extend(df, o, h, l, c, v=None):
    """Append bars continuing hourly from df's last timestamp."""
    n = len(c)
    t = (df["t"].iloc[-1] + (np.arange(n) + 1) * 3_600_000).astype("int64")
    if v is None:
        v = np.full(n, 100.0)
    extra = pd.DataFrame(
        {
            "t": t,
            "o": np.asarray(o, dtype=float),
            "h": np.asarray(h, dtype=float),
            "l": np.asarray(l, dtype=float),
            "c": np.asarray(c, dtype=float),
            "v": np.asarray(v, dtype=float),
        }
    )
    return pd.concat([df, extra], ignore_index=True)


class TestWeekendIndicators(unittest.TestCase):
    def test_day_open_and_fri_ret(self):
        # Friday closes 100 -> 105 by bar 19; day_open is the
        # Friday 00:00 open (100) for all Friday bars.
        ind = indicators.add_indicators(_friday_base())
        self.assertEqual(ind["day_open"].iloc[0], 100.0)
        self.assertEqual(ind["day_open"].iloc[19], 100.0)
        self.assertAlmostEqual(ind["fri_ret"].iloc[19], 5.0)
        self.assertAlmostEqual(ind["fri_ret"].iloc[0], 0.0)

    def test_day_open_resets_next_day(self):
        # Bar 24 is Saturday 00:00: its day_open is its own
        # open, and fri_ret restarts from there.
        df = _friday_base()
        df = _extend(df, [106.0], [106.5], [105.5], [106.0])  # bar 20 Fri 20:00
        df = _extend(df, [106.0] * 4, [106.5] * 4, [105.5] * 4, [106.0] * 4)  # bars 21-24
        ind = indicators.add_indicators(df)
        self.assertEqual(ind["day_open"].iloc[24], 106.0)
        self.assertAlmostEqual(ind["fri_ret"].iloc[24], 0.0)

    def test_atr14_hand_checked_flat(self):
        # Flat h=110, l=100, c=105: every true range is 10, so
        # Wilder ATR(14) is 10.0 from its first valid bar (13).
        c = [105.0] * 70
        ind = indicators.add_indicators(_mk(c, [110.0] * 70, [100.0] * 70, c))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)

    def test_weekday_hour_columns(self):
        # Bar 0 is Friday 00:00, bar 19 Friday 19:00, bar 24
        # Saturday 00:00, bar 71 Sunday 23:00.
        c = [100.0] * 72
        ind = indicators.add_indicators(_mk(c, [x + 0.5 for x in c], [x - 0.5 for x in c], c))
        self.assertEqual(ind["weekday"].iloc[0], 4)
        self.assertEqual(ind["hour"].iloc[0], 0)
        self.assertEqual(ind["weekday"].iloc[19], 4)
        self.assertEqual(ind["hour"].iloc[19], 19)
        self.assertEqual(ind["weekday"].iloc[24], 5)
        self.assertEqual(ind["weekday"].iloc[71], 6)
        self.assertEqual(ind["hour"].iloc[71], 23)


class TestWeekendSignals(unittest.TestCase):
    def test_positive_friday_enters_long(self):
        # Friday 100 -> 105: long_entry only on bar 19.
        sig = signals.add_signals(indicators.add_indicators(_friday_base()))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [19])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_negative_friday_enters_short(self):
        # Friday 110 -> 100: short_entry only on bar 19.
        sig = signals.add_signals(indicators.add_indicators(_friday_base(start=110.0, end=100.0)))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [19])
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_flat_friday_trades_nothing(self):
        # Friday closes flat at 100: fri_ret is 0 at bar 19,
        # so neither side fires.
        sig = signals.add_signals(indicators.add_indicators(_friday_base(start=100.0, end=100.0)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_volatility_filter_skips_weekend(self):
        # Positive Friday, but the 19:00 bar's range is 150
        # (h=200, l=50) against ATR(14) ~11.6 after the bar's
        # own true range feeds in: 150 > 2 x ATR, so the
        # weekend is skipped despite the positive return.
        df = _friday_base()
        df.loc[19, "o"] = 105.0
        df.loc[19, "h"] = 200.0
        df.loc[19, "l"] = 50.0
        df.loc[19, "c"] = 106.0
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_only_friday_19_fires(self):
        # A full rising week (168 bars, Fri 00:00 -> next Fri
        # 00:00): the only long_entry is Friday 19:00 (bar 19),
        # even though Saturday 19:00 (bar 43) also has a
        # positive day return. The only exits are Sunday 23:00
        # (bar 71).
        c = np.linspace(100.0, 110.0, 168)
        sig = signals.add_signals(indicators.add_indicators(_mk(c, c + 0.5, c - 0.5, c)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [19])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [71])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [71])

    def test_no_lookahead_truncation(self):
        c = np.linspace(100.0, 110.0, 600)
        full = _mk(c, c + 0.5, c - 0.5, c)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (20, 100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("atr14", "day_open", "fri_ret"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))


class TestWeekendHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        c = [100.0] * 2000
        sig = signals.add_signals(indicators.add_indicators(_mk(c, [x + 0.5 for x in c], [x - 0.5 for x in c], c)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: fri_ret is 0 every Friday, so no entries.
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_short_series_no_crash(self):
        c = [100.0] * 5
        sig = signals.add_signals(indicators.add_indicators(_mk(c, [x + 0.5 for x in c], [x - 0.5 for x in c], c)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)

    def test_nan_bars_no_crash(self):
        c = [100.0] * 70
        df = _mk(c, [x + 0.5 for x in c], [x - 0.5 for x in c], c)
        df.loc[40, "c"] = np.nan
        sig = signals.add_signals(indicators.add_indicators(df))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.weekend_effect as mod

        self.assertEqual(mod.SPEC.slug, "weekend_effect")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 56)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs)
        self.assertTrue(risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 30)


if __name__ == "__main__":
    unittest.main()
