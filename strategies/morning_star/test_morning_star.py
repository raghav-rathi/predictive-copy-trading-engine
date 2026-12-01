"""Morning Star tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.morning_star import indicators, risk, signals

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


def _base(n_bars=60, start=120.0, step=-1.0 / 3.0):
    """Declining base: closes start -> start + step*(n-1),
    h=c+5, l=c-5, ATR ~10.3. EMA(50) lags above the close,
    so close < EMA(50) (downtrend) holds."""
    c = [start + step * i for i in range(n_bars)]
    return _mk(c, [x + 5.0 for x in c], [x - 5.0 for x in c], c)


def _extend(df, o, h, l, c):
    return pd.concat([df, _mk(o, h, l, c)], ignore_index=True)


def _pattern_bars():
    """The canonical completing pattern (bars 60, 61, 62):
    c1 red 100->90 (body 10), c2 star 89.5->90.5 (body 1,
    opens below c1's 90), c3 green 90.5->97 (past the 95
    midpoint)."""
    return (
        [100.0, 89.5, 90.5],
        [101.0, 91.0, 98.0],
        [89.0, 89.0, 90.0],
        [90.0, 90.5, 97.0],
    )


class TestMorningStarIndicators(unittest.TestCase):
    def test_ema50_hand_checked_flat(self):
        # Flat c=105: EMA(50) is 105 from its first valid bar (49).
        ind = indicators.add_indicators(_flat(70))
        self.assertAlmostEqual(ind["ema50"].iloc[49], 105.0)
        self.assertAlmostEqual(ind["ema50"].iloc[69], 105.0)
        self.assertTrue(pd.isna(ind["ema50"].iloc[48]))

    def test_atr14_hand_checked_flat(self):
        # Flat h=110, l=100, c=105: every true range is 10, so
        # Wilder ATR(14) is 10.0 from its first valid bar (13).
        ind = indicators.add_indicators(_flat(70))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)


class TestMorningStarSignals(unittest.TestCase):
    def test_pattern_completes(self):
        df = _extend(_base(), *_pattern_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [62])
        # Support is the star's low, frozen at completion.
        self.assertTrue(pd.isna(sig["morning_star_support"].iloc[61]))
        self.assertAlmostEqual(sig["morning_star_support"].iloc[62], 89.0)

    def test_c2_body_too_big_fails(self):
        # c2 body is 6 (88->94) >= 0.5 x ATR (~5); every
        # other leg passes (opens 88 < 90, c3 97 past 95).
        df = _extend(
            _base(),
            [100.0, 88.0, 94.0],
            [101.0, 95.0, 98.0],
            [89.0, 88.0, 90.0],
            [90.0, 94.0, 97.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_c2_opens_above_c1_close_fails(self):
        # c2 opens at 90.5, above c1's close of 90.
        df = _extend(
            _base(),
            [100.0, 90.5, 91.0],
            [101.0, 92.0, 98.0],
            [89.0, 90.0, 90.0],
            [90.0, 91.0, 97.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_c3_below_midpoint_fails(self):
        # c3 closes at 94, below c1's body midpoint
        # (100+90)/2=95.
        df = _extend(
            _base(),
            [100.0, 89.5, 90.5],
            [101.0, 91.0, 95.0],
            [89.0, 89.0, 90.0],
            [90.0, 90.5, 94.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_c1_body_too_small_fails(self):
        # c1 body is 3 (100->97) < 0.5 x ATR (~5); the star
        # leg (96.5->97.5, opens below 97) and the c3 leg
        # (99 past midpoint 98.5) pass.
        df = _extend(
            _base(),
            [100.0, 96.5, 97.5],
            [101.0, 98.0, 100.0],
            [95.0, 96.0, 97.0],
            [97.0, 97.5, 99.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_c3_not_green_fails(self):
        # c3 is red (97->96) although its close (96) is past
        # the midpoint (95); no entry.
        df = _extend(
            _base(),
            [100.0, 89.5, 97.0],
            [101.0, 91.0, 98.0],
            [89.0, 89.0, 90.0],
            [90.0, 90.5, 96.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_uptrend_filter_blocks(self):
        # Rising base (70 -> ~109, EMA(50) ~95): every
        # pattern leg passes (body 10, star 99.5->100.5,
        # c3 107 past midpoint 105) but the close (107)
        # sits above EMA(50): no entry.
        df = _extend(
            _base(60, start=70.0, step=2.0 / 3.0),
            [110.0, 99.5, 100.5],
            [111.0, 101.0, 108.0],
            [99.0, 99.0, 100.0],
            [100.0, 100.5, 107.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_exit_on_star_low_break(self):
        df = _extend(_base(), *_pattern_bars())
        # Closes 91 (holds above star low 89), then 88 (breaks it).
        df = _extend(df, [91.0, 91.0], [92.0, 92.0], [90.0, 88.0], [91.0, 88.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [62])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [64])
        self.assertAlmostEqual(sig["morning_star_support"].iloc[64], 89.0)

    def test_no_exit_while_above_star_low(self):
        df = _extend(_base(), *_pattern_bars())
        df = _extend(df, [91.0, 91.0], [92.0, 92.0], [90.0, 90.0], [91.0, 92.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [])

    def test_shorts_all_false(self):
        df = _extend(_base(), *_pattern_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["short_entry"].any()))
        self.assertFalse(bool(sig["short_exit"].any()))


class TestMorningStarHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["ema50"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: close == EMA50, so no downtrend and no pattern.
        self.assertFalse(bool(sig["long_entry"].any()))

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
        # A NaN close mid-series must not poison the signals.
        df = _flat(70)
        df.loc[40, "c"] = np.nan
        sig = signals.add_signals(indicators.add_indicators(df))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.morning_star as mod

        self.assertEqual(mod.SPEC.slug, "morning_star")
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
