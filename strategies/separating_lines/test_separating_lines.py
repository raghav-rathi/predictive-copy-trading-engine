"""Separating lines tests. Network-free, synthetic data only.

Hand-checked numbers: the flat baseline (o=c=105, h=110,
l=100) has TR = 10 every bar, so ATR(14) = 10.0 exactly
through bar 69. The bullish completion bars 70..71 have
TRs 6 and 9, so Wilder ATR at bar 71 is
10 -> 9.714286 -> 9.663265; SMA(20) at bar 71 is
(18x105 + 100+108)/20 = 104.9. The bearish mirror has
the same TRs, so ATR at bar 71 is also 9.663265 and
SMA(20) is (18x105 + 110+102)/20 = 105.1.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.separating_lines import indicators, risk, signals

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


# Bullish separating line completing at bar 71:
# c1 black body 4 (o=104, c=100), c2 white from (nearly)
# the same open (o=104.5), closing at 108 above c1's open.
BULL_O = [104.0, 104.5]
BULL_H = [105.0, 109.0]
BULL_L = [99.0, 104.0]
BULL_C = [100.0, 108.0]

# Bearish mirror completing at bar 71.
BEAR_O = [106.0, 105.5]
BEAR_H = [111.0, 106.0]
BEAR_L = [105.0, 101.0]
BEAR_C = [110.0, 102.0]


def _bull_df():
    return _extend(_flat(70), BULL_O, BULL_H, BULL_L, BULL_C)


def _bear_df():
    return _extend(_flat(70), BEAR_O, BEAR_H, BEAR_L, BEAR_C)


class TestSeparatingIndicators(unittest.TestCase):
    def test_bullish_hand_checked_values(self):
        ind = indicators.add_indicators(_bull_df())
        r = ind.iloc[71]
        self.assertAlmostEqual(r["atr14"], 9.663265, places=3)
        self.assertAlmostEqual(r["sma20"], 104.9, places=2)
        self.assertAlmostEqual(r["body"], 3.5)  # c2 white body
        self.assertAlmostEqual(ind.iloc[70]["body_abs"], 4.0)  # c1 black body
        self.assertTrue(bool(r["separating_bull"]))
        self.assertFalse(bool(r["separating_bear"]))

    def test_bearish_hand_checked_values(self):
        ind = indicators.add_indicators(_bear_df())
        r = ind.iloc[71]
        self.assertAlmostEqual(r["atr14"], 9.663265, places=3)
        self.assertAlmostEqual(r["sma20"], 105.1, places=2)
        self.assertAlmostEqual(r["body"], -3.5)  # c2 black body
        self.assertAlmostEqual(ind.iloc[70]["body_abs"], 4.0)  # c1 white body
        self.assertTrue(bool(r["separating_bear"]))
        self.assertFalse(bool(r["separating_bull"]))

    def test_flat_bars_never_complete(self):
        ind = indicators.add_indicators(_flat(200))
        self.assertFalse(bool(ind["separating_bull"].any()))
        self.assertFalse(bool(ind["separating_bear"].any()))


class TestSeparatingSignals(unittest.TestCase):
    def test_bullish_completes(self):
        sig = signals.add_signals(indicators.add_indicators(_bull_df()))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [71])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_bearish_completes(self):
        sig = signals.add_signals(indicators.add_indicators(_bear_df()))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [71])
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_bullish_fails_when_opens_too_far_apart(self):
        # c2 opens at 106, a full 2.0 away from c1's open of
        # 104 -- far outside the 0.1 x ATR (~0.97) tolerance.
        o = list(BULL_O); h = list(BULL_H); l = list(BULL_L); c = list(BULL_C)
        o[1] = 106.0
        c[1] = 108.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_bearish_fails_when_opens_too_far_apart(self):
        o = list(BEAR_O); h = list(BEAR_H); l = list(BEAR_L); c = list(BEAR_C)
        o[1] = 104.0
        c[1] = 102.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_bullish_fails_when_c2_close_short_of_c1_open(self):
        # c1 opens at 110 (above the ~105 SMA), c2 is white
        # (109.8 > 109.5) and opens within tolerance, but
        # closes at 109.8, below c1's open of 110 -- the
        # white line never separates upward. The trend
        # filter passes (109.8 > SMA 105.29), so the close
        # rule alone blocks the entry.
        o = [110.0, 109.5]
        h = [111.0, 110.5]
        l = [105.0, 109.0]
        c = [106.0, 109.8]
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_bearish_fails_when_c2_close_short_of_c1_open(self):
        # c1 opens at 100 (below the ~105 SMA), c2 is black
        # (100.2 < 100.5) and opens within tolerance, but
        # closes at 100.2, above c1's open of 100. The
        # trend filter passes (100.2 < SMA 104.71), so the
        # close rule alone blocks the entry.
        o = [100.0, 100.5]
        h = [105.0, 101.0]
        l = [99.0, 99.5]
        c = [104.0, 100.2]
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_bullish_fails_when_c1_body_too_small(self):
        # c1 black body 1.5 < 0.3 x ATR (~2.9).
        o = list(BULL_O); h = list(BULL_H); l = list(BULL_L); c = list(BULL_C)
        c[0] = 102.5
        l[0] = 102.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_bearish_fails_when_c1_body_too_small(self):
        # c1 white body 1.5 < 0.3 x ATR (~2.9).
        o = list(BEAR_O); h = list(BEAR_H); l = list(BEAR_L); c = list(BEAR_C)
        c[0] = 107.5
        h[0] = 108.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_bullish_gated_by_trend_filter(self):
        # c2 closes at 104.5, above c1's open (104) but
        # below the SMA(20) of 104.725 -- no uptrend.
        o = list(BULL_O); h = list(BULL_H); l = list(BULL_L); c = list(BULL_C)
        o[1] = 104.2
        c[1] = 104.5
        h[1] = 105.0
        l[1] = 104.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_bearish_gated_by_trend_filter(self):
        # c2 closes at 105.5, below c1's open (106) but
        # above the SMA(20) of 105.275 -- no downtrend.
        o = list(BEAR_O); h = list(BEAR_H); l = list(BEAR_L); c = list(BEAR_C)
        o[1] = 105.8
        c[1] = 105.5
        h[1] = 106.0
        l[1] = 105.0
        sig = signals.add_signals(
            indicators.add_indicators(_extend(_flat(70), o, h, l, c))
        )
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_long_exit_on_sma_cross_below(self):
        df = _flat(70)
        # Close rises to 110 (above SMA 105.25), then 100
        # crosses below SMA 105.0 at bar 71.
        df = _extend(df, [105.0, 110.0], [111.0, 111.0], [104.0, 99.0], [110.0, 100.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [71])
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_short_exit_on_sma_cross_above(self):
        df = _flat(70)
        # Close dips to 100 (below SMA 104.75), then 110
        # crosses above SMA 105.0 at bar 71.
        df = _extend(df, [105.0, 100.0], [106.0, 111.0], [99.0, 99.0], [100.0, 110.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [71])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])


class TestSeparatingHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["sma20"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit",
                    "separating_bull", "separating_bear"):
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
                        "separating_bull", "separating_bear"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(5)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)

    def test_registration_imports_cleanly(self):
        import strategies.separating_lines as mod

        self.assertEqual(mod.SPEC.slug, "separating_lines")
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
