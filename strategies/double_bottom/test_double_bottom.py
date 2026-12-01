"""Double Bottom tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.double_bottom import indicators, risk, signals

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
    """Flat bars: h=110, l=100, c=105 -- ATR 10."""
    return _mk([c] * n_bars, [110.0] * n_bars, [100.0] * n_bars, [c] * n_bars)


def _base(n_bars=60, c=100.0):
    """Flat base: h=c+5, l=c-5, ATR ~10."""
    return _mk([c] * n_bars, [c + 5.0] * n_bars, [c - 5.0] * n_bars, [c] * n_bars)


def _extend(df, o, h, l, c):
    return pd.concat([df, _mk(o, h, l, c)], ignore_index=True)


def _w_bars(entry_c=111.0):
    """The canonical W (bars 60..72): bottom 1 at 60 (low 90),
    rebound 61-70 peaking at 110, bottom 2 at 71 (low 91,
    rejection close 100), breakout close at 72.

    ATR at 71 is ~7.7, so the 20-point pattern height clears
    the 1.5xATR peak test (~11.5) and |91-90|/90 = 1.1% is
    inside the 2% tolerance. Neckline 110, bottom 90,
    target 130."""
    reb_o = [94, 96, 98, 100, 102, 104, 106, 107, 108, 108]
    reb_h = [x + 2 for x in reb_o]
    reb_l = [x - 2 for x in reb_o]
    reb_c = [x + 1 for x in reb_o]
    return (
        [100.0] + reb_o + [100.0, 100.0],
        [101.0] + reb_h + [102.0, 112.0],
        [90.0] + reb_l + [91.0, 100.0],
        [92.0] + reb_c + [100.0, entry_c],
    )


class TestDoubleBottomIndicators(unittest.TestCase):
    def test_atr14_hand_checked_flat(self):
        # Flat h=110, l=100, c=105: every true range is 10, so
        # Wilder ATR(14) is 10.0 from its first valid bar (13).
        ind = indicators.add_indicators(_flat(70))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)


class TestDoubleBottomSignals(unittest.TestCase):
    def test_pattern_completes_and_breaks_out(self):
        df = _extend(_base(), *_w_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [72])
        self.assertAlmostEqual(sig["db_neckline"].iloc[71], 110.0)
        self.assertAlmostEqual(sig["db_bottom"].iloc[71], 90.0)
        self.assertAlmostEqual(sig["db_target"].iloc[71], 130.0)
        # No pattern state before the second bottom confirms.
        self.assertTrue(pd.isna(sig["db_neckline"].iloc[70]))
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [])

    def test_second_bottom_too_far_fails(self):
        # Second bottom low 87: |87-90|/90 = 3.3% > 2%.
        o, h, l, c = _w_bars()
        l[11] = 87.0  # bar 71 low
        df = _extend(_base(), o, h, l, c)
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        self.assertTrue(pd.isna(sig["db_neckline"].iloc[72]))

    def test_rebound_peak_too_small_fails(self):
        # Rebound highs capped at 98: height 98-90 = 8 < 1.5xATR.
        reb_o = [94, 95, 96, 96, 96, 96, 96, 96, 96, 96]
        reb_h = [x + 2 for x in reb_o]
        reb_l = [x - 2 for x in reb_o]
        reb_c = [x + 1 for x in reb_o]
        df = _extend(
            _base(),
            [100.0] + reb_o + [100.0, 100.0],
            [101.0] + reb_h + [102.0, 112.0],
            [90.0] + reb_l + [91.0, 100.0],
            [92.0] + reb_c + [100.0, 111.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_second_bottom_no_rejection_fails(self):
        # Second-bottom bar closes at 93, below its range
        # midpoint (102+91)/2 = 96.5: no rejection candle.
        o, h, l, c = _w_bars()
        c[11] = 93.0  # bar 71 close
        df = _extend(_base(), o, h, l, c)
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_bottoms_too_close_fails(self):
        # Second bottom at bar 65, only 5 bars after the first:
        # separation < 10 bars. (Its low 89 is a new 10-bar low
        # because it undercuts the first bottom's 90.)
        reb_o = [94, 96, 98, 100]
        reb_h = [x + 2 for x in reb_o]
        reb_l = [x - 2 for x in reb_o]
        reb_c = [x + 1 for x in reb_o]
        df = _extend(
            _base(),
            [100.0] + reb_o + [100.0, 100.0],
            [101.0] + reb_h + [102.0, 112.0],
            [90.0] + reb_l + [89.0, 100.0],
            [92.0] + reb_c + [100.0, 111.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_breakout_too_late_fails(self):
        # Pattern confirms at 71, but the close above the
        # neckline only arrives at bar 113: 42 bars later,
        # past the 40-bar freshness window.
        df = _extend(_base(), *_w_bars(entry_c=100.0))
        flat_o = [100.0] * 40
        df = _extend(df, flat_o, [105.0] * 40, [95.0] * 40, [100.0] * 40)
        df = _extend(df, [100.0], [112.0], [100.0], [111.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_pattern_invalidated_by_lower_low(self):
        # After the pattern confirms at 71, a new swing low at
        # bar 75 undercuts the bottom by >2% (87 < 88.2): the
        # pattern dies and the later breakout never fires.
        df = _extend(_base(), *_w_bars(entry_c=100.0))
        df = _extend(
            df,
            [100.0, 100.0, 100.0, 100.0],
            [105.0, 105.0, 105.0, 112.0],
            [95.0, 95.0, 87.0, 100.0],
            [100.0, 100.0, 95.0, 111.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        self.assertTrue(pd.isna(sig["db_neckline"].iloc[76]))

    def test_exit_on_bottom_break(self):
        df = _extend(_base(), *_w_bars())
        # Closes 95 (holds above the 90 bottom), then 89. The
        # break bar's low (89.5) stays within 2% of the bottom,
        # so the pattern is not invalidated first.
        df = _extend(df, [95.0, 95.0], [96.0, 96.0], [94.0, 89.5], [95.0, 89.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [72])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [74])
        self.assertAlmostEqual(sig["db_bottom"].iloc[74], 90.0)

    def test_exit_on_target(self):
        df = _extend(_base(), *_w_bars())
        # Close 131 clears the 130 projected target.
        df = _extend(df, [130.0], [132.0], [129.0], [131.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [72])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [73])

    def test_no_exit_while_inside_pattern(self):
        df = _extend(_base(), *_w_bars())
        df = _extend(df, [110.0, 110.0], [112.0, 112.0], [108.0, 108.0], [111.0, 112.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [])

    def test_shorts_all_false(self):
        df = _extend(_base(), *_w_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["short_entry"].any()))
        self.assertFalse(bool(sig["short_exit"].any()))


class TestDoubleBottomHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: no swing-low events, no pattern.
        self.assertFalse(bool(sig["long_entry"].any()))

    def test_no_lookahead_truncation(self):
        full = _flat(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            av, bv = ind_full["atr14"].iloc[j], ind_tr["atr14"].iloc[j]
            self.assertTrue((pd.isna(av) and pd.isna(bv)) or av == bv, j)
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_no_lookahead_truncation_with_pattern(self):
        full = _extend(_base(), *_w_bars())
        sig_full = signals.add_signals(indicators.add_indicators(full))
        for j in (65, 71, 72):
            sig_tr = signals.add_signals(
                indicators.add_indicators(full.iloc[: j + 1])
            )
            for col in ("long_entry", "long_exit", "db_neckline", "db_bottom", "db_target"):
                a, b = sig_full[col].iloc[j], sig_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(a) and pd.isna(b)) or a == b, (col, j)
                )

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
        import strategies.double_bottom as mod

        self.assertEqual(mod.SPEC.slug, "double_bottom")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 4.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 240)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs)
        self.assertFalse(risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 60)


if __name__ == "__main__":
    unittest.main()
