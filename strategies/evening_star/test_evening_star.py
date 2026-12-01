"""Evening Star tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.evening_star import indicators, risk, signals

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


def _base(n_bars=60, start=80.0, step=1.0 / 3.0):
    """Rising base: closes start -> start + step*(n-1),
    h=c+5, l=c-5, ATR ~10.3. EMA(50) lags below the close,
    so close > EMA(50) (uptrend) holds."""
    c = [start + step * i for i in range(n_bars)]
    return _mk(c, [x + 5.0 for x in c], [x - 5.0 for x in c], c)


def _extend(df, o, h, l, c):
    return pd.concat([df, _mk(o, h, l, c)], ignore_index=True)


def _pattern_bars():
    """The canonical completing pattern (bars 60, 61, 62):
    c1 green 100->110 (body 10), c2 star 110.5->109.5
    (body 1, opens above c1's 110), c3 red 109.5->103
    (past the 105 midpoint)."""
    return (
        [100.0, 110.5, 109.5],
        [111.0, 111.0, 110.0],
        [99.0, 109.0, 102.0],
        [110.0, 109.5, 103.0],
    )


class TestEveningStarIndicators(unittest.TestCase):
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


class TestEveningStarSignals(unittest.TestCase):
    def test_pattern_completes(self):
        df = _extend(_base(), *_pattern_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [62])
        # Resistance is the star's high, frozen at completion.
        self.assertTrue(pd.isna(sig["evening_star_resistance"].iloc[61]))
        self.assertAlmostEqual(sig["evening_star_resistance"].iloc[62], 111.0)

    def test_c2_body_too_big_fails(self):
        # c2 body is 6 (111->117) >= 0.5 x ATR (~5); every
        # other leg passes (opens 111 > 110, c3 103 past 105).
        df = _extend(
            _base(),
            [100.0, 111.0, 117.0],
            [111.0, 118.0, 118.0],
            [99.0, 110.0, 102.0],
            [110.0, 117.0, 103.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_c2_opens_below_c1_close_fails(self):
        # c2 opens at 109.5, below c1's close of 110.
        df = _extend(
            _base(),
            [100.0, 109.5, 110.0],
            [111.0, 111.0, 111.0],
            [99.0, 109.0, 102.0],
            [110.0, 110.5, 103.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_c3_above_midpoint_fails(self):
        # c3 closes at 106, above c1's body midpoint
        # (100+110)/2=105.
        df = _extend(
            _base(),
            [100.0, 110.5, 109.5],
            [111.0, 111.0, 110.0],
            [99.0, 109.0, 102.0],
            [110.0, 109.5, 106.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_c1_body_too_small_fails(self):
        # c1 body is 3 (100->103) < 0.5 x ATR (~5); the star
        # leg (103.5->102.5, opens above 103) and the c3 leg
        # (101 past midpoint 101.5) pass.
        df = _extend(
            _base(),
            [100.0, 103.5, 102.5],
            [104.0, 104.0, 103.0],
            [99.0, 102.0, 100.0],
            [103.0, 102.5, 101.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_c3_not_red_fails(self):
        # c3 is green (103->104) although its close (104) is
        # past the midpoint (105); no entry.
        df = _extend(
            _base(),
            [100.0, 110.5, 103.0],
            [111.0, 111.0, 105.0],
            [99.0, 109.0, 102.0],
            [110.0, 109.5, 104.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_downtrend_filter_blocks(self):
        # Declining base (130 -> ~91, EMA(50) ~105): every
        # pattern leg passes (body 10, star 110.5->109.5,
        # c3 103 past midpoint 105) but the close (103)
        # sits below EMA(50): no entry.
        df = _extend(
            _base(60, start=130.0, step=-2.0 / 3.0),
            [100.0, 110.5, 109.5],
            [111.0, 111.0, 110.0],
            [99.0, 109.0, 102.0],
            [110.0, 109.5, 103.0],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_exit_on_star_high_break(self):
        df = _extend(_base(), *_pattern_bars())
        # Closes 109 (holds below star high 111), then 112 (breaks it).
        df = _extend(df, [109.0, 111.0], [110.0, 112.0], [108.0, 110.0], [109.0, 112.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [62])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [64])
        self.assertAlmostEqual(sig["evening_star_resistance"].iloc[64], 111.0)

    def test_no_exit_while_below_star_high(self):
        df = _extend(_base(), *_pattern_bars())
        df = _extend(df, [109.0, 109.0], [110.0, 110.0], [108.0, 108.0], [109.0, 108.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [])

    def test_longs_all_false(self):
        df = _extend(_base(), *_pattern_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["long_exit"].any()))


class TestEveningStarHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["ema50"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: close == EMA50, so no uptrend and no pattern.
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
        # A NaN close mid-series must not poison the signals.
        df = _flat(70)
        df.loc[40, "c"] = np.nan
        sig = signals.add_signals(indicators.add_indicators(df))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.evening_star as mod

        self.assertEqual(mod.SPEC.slug, "evening_star")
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
        self.assertFalse(risk.RISK.allow_longs)
        self.assertTrue(risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 60)


if __name__ == "__main__":
    unittest.main()
