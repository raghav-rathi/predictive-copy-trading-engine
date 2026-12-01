"""Volatility Contraction Pattern tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.volatility_contraction import indicators, risk, signals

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


def _flat(n_bars=70, c=105.0, v=100.0):
    """Flat bars: h=c+5, l=c-5 (range 10), v=100."""
    return _mk([c] * n_bars, [c + 5.0] * n_bars, [c - 5.0] * n_bars,
               [c] * n_bars, [v] * n_bars)


def _extend(df, o, h, l, c, v=None):
    return pd.concat([df, _mk(o, h, l, c, v)], ignore_index=True)


def _vcp_bars(breakout_v=200.0, pullback2_low=107.0):
    """The canonical 2-contraction base on a 60-bar flat
    base at 100 (bars 60-85):

    rally      60-67: closes 101..112, swing high H1=113
                      at bar 66 (h=113)
    pullback 1 68-73: wide ranges (~4), swing low L1=104
                      at bar 71; d1 = (113-104)/113 = 7.96%
    rally      74-78: swing high H2=111 at bar 76
    pullback 2 79-84: narrow ranges (~1.5), swing low L2
                      at bar 81 (low = pullback2_low);
                      d2 = (111-107)/111 = 3.60% < 0.8*d1
                      and ATR shrinks (wide -> narrow ranges)
    breakout   85:    close 112 > base high 111, v=breakout_v
    """
    o = [100.0, 101.0, 103.0, 105.0, 107.0, 109.0, 111.0, 112.0,
         111.0, 109.0, 107.0, 106.0, 105.0, 105.5, 106.0, 107.5,
         109.0, 110.0, 109.5, 109.0, 108.5, 108.0, 107.5, 108.0,
         108.0, 108.5]
    h = [102.0, 104.0, 106.0, 108.0, 110.0, 112.0, 113.0, 112.0,
         112.0, 110.0, 108.0, 107.0, 106.0, 106.5, 108.0, 109.5,
         111.0, 110.5, 110.0, 109.5, 109.0, 108.5, 108.0, 108.5,
         109.0, 112.5]
    l = [100.0, 102.0, 104.0, 106.0, 108.0, 110.0, 111.0, 110.0,
         108.0, 106.0, 105.0, 104.0, 104.5, 105.0, 105.5, 107.0,
         108.5, 109.0, 108.5, 108.0, 107.5, pullback2_low, 107.5,
         107.5, 107.5, 108.0]
    c = [101.0, 103.0, 105.0, 107.0, 109.0, 111.0, 112.0, 111.0,
         109.0, 107.0, 106.0, 105.0, 105.5, 106.0, 107.5, 109.0,
         110.0, 109.5, 109.0, 108.5, 108.0, 107.5, 107.5, 108.0,
         108.5, 112.0]
    v = [100.0] * 25 + [breakout_v]
    return o, h, l, c, v


class TestVCPIndicators(unittest.TestCase):
    def test_ema50_hand_checked_flat(self):
        # Flat closes at 100: EMA(50) converges to 100 and
        # is exactly 100.0 from its first valid bar (49).
        ind = indicators.add_indicators(_flat(70, c=100.0))
        self.assertAlmostEqual(ind["ema50"].iloc[49], 100.0)
        self.assertAlmostEqual(ind["ema50"].iloc[69], 100.0)
        self.assertTrue(pd.isna(ind["ema50"].iloc[48]))

    def test_atr14_hand_checked_flat(self):
        ind = indicators.add_indicators(_flat(70))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)

    def test_vol_ma20_hand_checked(self):
        v = [100.0] * 19 + [300.0]
        ind = indicators.add_indicators(_mk([100.0] * 20, [105.0] * 20,
                                            [95.0] * 20, [100.0] * 20, v))
        self.assertAlmostEqual(ind["vol_ma20"].iloc[19], 110.0)


class TestVCPSignals(unittest.TestCase):
    def test_breakout_fires(self):
        df = _extend(_flat(60, c=100.0), *_vcp_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [85])
        # Pending base: high 111 (H2), low 107 (L2).
        self.assertAlmostEqual(sig["vcp_pending_high"].iloc[84], 111.0)
        self.assertAlmostEqual(sig["vcp_pending_low"].iloc[84], 107.0)
        # Stop level frozen at the breakout bar.
        self.assertAlmostEqual(sig["vcp_stop_level"].iloc[85], 107.0)
        self.assertTrue(pd.isna(sig["vcp_pending_high"].iloc[83]))

    def test_no_breakout_without_volume(self):
        # Breakout bar on average volume (100 < 1.3 x ~105).
        df = _extend(_flat(60, c=100.0), *_vcp_bars(breakout_v=100.0))
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        # ...but the base is still pending (not consumed).
        self.assertAlmostEqual(sig["vcp_pending_high"].iloc[85], 111.0)

    def test_pullback2_too_deep_no_base(self):
        # L2 = 103.5: d2 = (111-103.5)/111 = 6.76%, above
        # 0.8 x d1 (6.37%) -- contraction fails, no base.
        df = _extend(_flat(60, c=100.0),
                     *_vcp_bars(pullback2_low=103.5))
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        self.assertTrue(sig["vcp_pending_high"].isna().all())

    def test_exit_on_close_below_base_low(self):
        df = _extend(_flat(60, c=100.0), *_vcp_bars())
        # Closes 109 (holds above the 107 stop), then 106.5.
        df = _extend(df, [112.0, 109.0], [112.5, 109.5],
                     [108.5, 106.0], [109.0, 106.5])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [85])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [87])
        self.assertAlmostEqual(sig["vcp_stop_level"].iloc[87], 107.0)

    def test_no_exit_while_above_base_low(self):
        df = _extend(_flat(60, c=100.0), *_vcp_bars())
        df = _extend(df, [112.0, 109.0], [112.5, 109.5],
                     [108.5, 108.0], [109.0, 108.5])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [])

    def test_flat_series_no_entries(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertTrue(sig["vcp_pending_high"].isna().all())

    def test_shorts_all_false(self):
        df = _extend(_flat(60, c=100.0), *_vcp_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["short_entry"].any()))
        self.assertFalse(bool(sig["short_exit"].any()))


class TestVCPHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["ema50"].iloc[100:].isna().any())
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["vol_ma20"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_no_lookahead_truncation(self):
        full = _flat(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("ema50", "atr14", "vol_ma20"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_no_lookahead_truncation_vcp_series(self):
        # Same check on the canonical VCP series: the entry
        # at bar 85 must be identical on the truncated frame.
        full = _extend(_flat(60, c=100.0), *_vcp_bars())
        sig_full = signals.add_signals(indicators.add_indicators(full))
        for j in (70, 80, 84, 85):
            sig_tr = signals.add_signals(
                indicators.add_indicators(full.iloc[: j + 1]))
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
        import strategies.volatility_contraction as mod

        self.assertEqual(mod.SPEC.slug, "volatility_contraction")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertEqual(risk.RISK.target_atr_mult, 4.0)
        self.assertEqual(risk.RISK.max_hold_bars, 240)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs)
        self.assertFalse(risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 120)


if __name__ == "__main__":
    unittest.main()
