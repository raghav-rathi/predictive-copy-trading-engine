"""Breakaway pattern tests. Network-free, synthetic data only.

Hand-checked numbers: the flat baseline (o=c=105, h=110,
l=100) has TR = 10 every bar, so ATR(14) = 10.0 exactly
through bar 69. The bullish completion bars 70..74 have
TRs 12, 7, 4, 4, 9, so Wilder ATR at bar 74 is
10 -> 10.142857 -> 9.918367 -> 9.495627 -> 9.103082 ->
9.095719. SMA(20) at bar 74 is (15x105 + 94+88+86+84+92)/20
= 100.95. The bearish mirror has TRs 12, 7, 4, 4, 10, so
ATR at bar 74 is 9.167148 and SMA(20) is
(15x105 + 116+122+124+126+118)/20 = 109.05.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.breakaway_pattern import indicators, risk, signals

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
    return _mk([c] * n_bars, [110.0] * n_bars, [100.0] * n_bars, [c] * n_bars)


def _extend(df, o, h, l, c):
    return pd.concat([df, _mk(o, h, l, c)], ignore_index=True)


# Bullish breakaway completing at bar 74 (bars 70..74):
# c1 black body 10, c2 gaps down and closes lower, c3/c4
# small black bodies (2), c5 strong white closing above
# c2's close (88).
BULL_O = [104.0, 93.0, 88.0, 86.0, 84.0]
BULL_H = [105.0, 94.0, 89.0, 87.0, 93.0]
BULL_L = [93.0, 87.0, 85.0, 83.0, 84.0]
BULL_C = [94.0, 88.0, 86.0, 84.0, 92.0]

# Bearish mirror completing at bar 74.
BEAR_O = [106.0, 117.0, 122.0, 124.0, 126.0]
BEAR_H = [117.0, 123.0, 125.0, 127.0, 127.0]
BEAR_L = [105.0, 116.0, 121.0, 123.0, 117.0]
BEAR_C = [116.0, 122.0, 124.0, 126.0, 118.0]


def _bull_df():
    return _extend(_flat(70), BULL_O, BULL_H, BULL_L, BULL_C)


def _bear_df():
    return _extend(_flat(70), BEAR_O, BEAR_H, BEAR_L, BEAR_C)


class TestBreakawayIndicators(unittest.TestCase):
    def test_bullish_hand_checked_values(self):
        ind = indicators.add_indicators(_bull_df())
        r = ind.iloc[74]
        self.assertAlmostEqual(r["atr14"], 9.095719, places=3)
        self.assertAlmostEqual(r["sma20"], 100.95, places=2)
        self.assertAlmostEqual(r["body"], 8.0)  # c5 white body
        self.assertAlmostEqual(ind.iloc[70]["body"], -10.0)  # c1 black body
        self.assertAlmostEqual(ind.iloc[72]["body_abs"], 2.0)  # c3 small
        self.assertTrue(bool(r["breakaway_bull"]))
        self.assertFalse(bool(r["breakaway_bear"]))

    def test_bearish_hand_checked_values(self):
        ind = indicators.add_indicators(_bear_df())
        r = ind.iloc[74]
        self.assertAlmostEqual(r["atr14"], 9.167148, places=3)
        self.assertAlmostEqual(r["sma20"], 109.05, places=2)
        self.assertAlmostEqual(r["body"], -8.0)  # c5 black body
        self.assertAlmostEqual(ind.iloc[70]["body"], 10.0)  # c1 white body
        self.assertTrue(bool(r["breakaway_bear"]))
        self.assertFalse(bool(r["breakaway_bull"]))

    def test_flat_bars_never_complete(self):
        ind = indicators.add_indicators(_flat(200))
        self.assertFalse(bool(ind["breakaway_bull"].any()))
        self.assertFalse(bool(ind["breakaway_bear"].any()))


class TestBreakawaySignals(unittest.TestCase):
    def test_bullish_completes(self):
        sig = signals.add_signals(indicators.add_indicators(_bull_df()))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [74])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_bearish_completes(self):
        sig = signals.add_signals(indicators.add_indicators(_bear_df()))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [74])
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_bullish_fails_when_c3_body_too_big(self):
        # c3 body 6 > 0.5 x c1 body (5): the slowing leg is gone.
        o = list(BULL_O); h = list(BULL_H); l = list(BULL_L); c = list(BULL_C)
        c[2] = 82.0  # body 6, still a lower close
        l[2] = 81.0
        c[3] = 80.0  # keep c4 below c3
        o[3] = 82.0
        l[3] = 79.0
        c[4] = 90.0  # c5 still strong, closes above c2's 88
        o[4] = 80.0
        h[4] = 91.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_bearish_fails_when_c3_body_too_big(self):
        o = list(BEAR_O); h = list(BEAR_H); l = list(BEAR_L); c = list(BEAR_C)
        c[2] = 128.0  # body 6 > 5
        h[2] = 129.0
        c[3] = 130.0
        o[3] = 128.0
        h[3] = 131.0
        c[4] = 120.0
        o[4] = 130.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_bullish_fails_when_c5_close_short_of_c2(self):
        # c5 is a strong white candle (body 7) but closes at 87,
        # below c2's close of 88 -- it never reclaims the gap zone.
        o = list(BULL_O); h = list(BULL_H); l = list(BULL_L); c = list(BULL_C)
        o[4] = 80.0
        c[4] = 87.0
        h[4] = 88.0
        l[4] = 79.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_bearish_fails_when_c5_close_short_of_c2(self):
        # c5 is a strong black candle (body 7) but closes at 123,
        # above c2's close of 122.
        o = list(BEAR_O); h = list(BEAR_H); l = list(BEAR_L); c = list(BEAR_C)
        o[4] = 130.0
        c[4] = 123.0
        h[4] = 131.0
        l[4] = 122.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_bullish_fails_when_c2_does_not_gap_down(self):
        # c2 opens exactly at c1's close (94): no gap down.
        o = list(BULL_O); h = list(BULL_H); l = list(BULL_L); c = list(BULL_C)
        o[1] = 94.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_bearish_fails_when_c2_does_not_gap_up(self):
        # c2 opens exactly at c1's close (116): no gap up.
        o = list(BEAR_O); h = list(BEAR_H); l = list(BEAR_L); c = list(BEAR_C)
        o[1] = 116.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_bullish_gated_by_trend_filter(self):
        # Same 5 candles, but c5 closes at 104 -- above the
        # SMA(20) of 101.55, so the downtrend filter fails.
        o = list(BULL_O); h = list(BULL_H); l = list(BULL_L); c = list(BULL_C)
        c[4] = 104.0
        h[4] = 105.0
        l[4] = 83.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_bearish_gated_by_trend_filter(self):
        # c5 closes at 96 -- below the SMA(20) of 107.95.
        o = list(BEAR_O); h = list(BEAR_H); l = list(BEAR_L); c = list(BEAR_C)
        c[4] = 96.0
        h[4] = 127.0
        l[4] = 95.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_long_exit_on_sma_cross_above(self):
        df = _flat(70)
        # Close dips to 100 (below SMA 104.75), then 110 crosses
        # above SMA 105.0 at bar 71.
        df = _extend(df, [105.0, 100.0], [106.0, 111.0], [99.0, 99.0], [100.0, 110.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [71])
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_short_exit_on_sma_cross_below(self):
        df = _flat(70)
        # Close rises to 110 (above SMA 105.25), then 100 crosses
        # below SMA 105.0 at bar 71.
        df = _extend(df, [105.0, 110.0], [111.0, 111.0], [104.0, 99.0], [110.0, 100.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [71])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])


class TestBreakawayHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["sma20"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit",
                    "breakaway_bull", "breakaway_bear"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_no_lookahead_truncation(self):
        full = _flat(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("body", "body_abs", "atr14", "sma20"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit",
                        "breakaway_bull", "breakaway_bear"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(5)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)

    def test_registration_imports_cleanly(self):
        import strategies.breakaway_pattern as mod

        self.assertEqual(mod.SPEC.slug, "breakaway_pattern")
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
        self.assertTrue(risk.RISK.allow_longs and risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 60)


if __name__ == "__main__":
    unittest.main()
