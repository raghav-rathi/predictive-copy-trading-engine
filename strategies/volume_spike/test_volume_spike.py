"""Volume Spike tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.volume_spike import indicators, risk, signals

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
    """Flat bars: h=c+5, l=c-5 (range 10), v=100 --
    vol_ma20 100, range_med20 10, ATR 10."""
    return _mk([c] * n_bars, [c + 5.0] * n_bars, [c - 5.0] * n_bars,
               [c] * n_bars, [v] * n_bars)


def _extend(df, o, h, l, c, v=None):
    return pd.concat([df, _mk(o, h, l, c, v)], ignore_index=True)


def _sell_climax_bars():
    """Climax bar (60) + confirming bar (61):
    climax o=102 h=108 l=90 c=100 (down bar, range 18,
    close 100 above the 99 midpoint), v=300; the
    20-bar vol mean at bar 60 is (19*100+300)/20=110,
    so 2.5x = 275 <= 300 and 1.5x median range = 15
    <= 18. Confirmation bar closes 102 > 99."""
    return (
        [102.0, 100.0],
        [108.0, 104.0],
        [90.0, 99.0],
        [100.0, 102.0],
        [300.0, 100.0],
    )


def _buy_climax_bars():
    """Climax bar (60) + confirming bar (61):
    climax o=98 h=110 l=92 c=100 (up bar, range 18,
    close 100 below the 101 midpoint), v=300.
    Confirmation bar closes 99 < 101."""
    return (
        [98.0, 100.0],
        [110.0, 101.0],
        [92.0, 98.0],
        [100.0, 99.0],
        [300.0, 100.0],
    )


class TestVolumeSpikeIndicators(unittest.TestCase):
    def test_vol_ma20_hand_checked(self):
        # 19 bars at v=100 then one at 300: vol_ma20 at
        # bar 19 is (19*100 + 300) / 20 = 110.
        v = [100.0] * 19 + [300.0]
        ind = indicators.add_indicators(_mk([100.0] * 20, [105.0] * 20,
                                            [95.0] * 20, [100.0] * 20, v))
        self.assertAlmostEqual(ind["vol_ma20"].iloc[19], 110.0)
        self.assertTrue(pd.isna(ind["vol_ma20"].iloc[18]))

    def test_range_med20_hand_checked(self):
        # 19 bars range 10 then one range 18: the 20-bar
        # median is still 10.
        ind = indicators.add_indicators(
            _extend(_flat(19), [100.0], [109.0], [91.0], [100.0]))
        self.assertAlmostEqual(ind["range_med20"].iloc[19], 10.0)

    def test_atr14_hand_checked_flat(self):
        ind = indicators.add_indicators(_flat(70))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)


class TestVolumeSpikeSignals(unittest.TestCase):
    def test_long_on_confirmed_selling_climax(self):
        df = _extend(_flat(60), *_sell_climax_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])
        self.assertFalse(bool(sig["short_entry"].any()))
        # Invalidation level is the climax bar's low (90).
        self.assertAlmostEqual(sig["volume_spike_long_level"].iloc[61], 90.0)
        self.assertTrue(pd.isna(sig["volume_spike_long_level"].iloc[60]))

    def test_short_on_confirmed_buying_climax(self):
        df = _extend(_flat(60), *_buy_climax_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [61])
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertAlmostEqual(sig["volume_spike_short_level"].iloc[61], 110.0)

    def test_no_confirmation_no_entry(self):
        # Confirmation bar closes 98.5, below the climax
        # midpoint 99: no fade entry.
        df = _extend(_flat(60), [102.0, 100.0], [108.0, 104.0],
                     [90.0, 98.0], [100.0, 98.5], [300.0, 100.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_volume_too_low_fails(self):
        # v=200 < 2.5 x vol_ma20 (2.5 x 105 = 262.5).
        df = _extend(_flat(60), [102.0, 100.0], [108.0, 104.0],
                     [90.0, 99.0], [100.0, 102.0], [200.0, 100.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_range_too_small_fails(self):
        # Range 12 < 1.5 x median range (15); the close (101)
        # is in the upper half of a down bar, so only the
        # range test fails.
        df = _extend(_flat(60), [102.0, 100.0], [106.0, 104.0],
                     [94.0, 99.0], [101.0, 102.0], [300.0, 100.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_close_in_wrong_half_fails(self):
        # Down bar closing 95, in the LOWER half of its
        # range (midpoint 99): not a selling climax.
        df = _extend(_flat(60), [102.0, 100.0], [108.0, 104.0],
                     [90.0, 94.0], [95.0, 102.0], [300.0, 100.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_exit_on_close_below_climax_low(self):
        df = _extend(_flat(60), *_sell_climax_bars())
        # Closes 91 (holds above the 90 level), then 89.
        df = _extend(df, [91.0, 91.0], [92.0, 92.0], [90.0, 88.0],
                     [91.0, 89.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [61])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [63])
        self.assertAlmostEqual(sig["volume_spike_long_level"].iloc[63], 90.0)

    def test_no_exit_while_above_climax_low(self):
        df = _extend(_flat(60), *_sell_climax_bars())
        df = _extend(df, [91.0, 91.0], [92.0, 92.0], [90.0, 90.0],
                     [91.0, 92.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [])

    def test_opposite_climax_exits(self):
        df = _extend(_flat(60), *_sell_climax_bars())
        # A confirmed buying climax at bars 62/63 exits
        # the long and enters short.
        df = _extend(df, [98.0, 100.0], [110.0, 101.0], [92.0, 98.0],
                     [100.0, 99.0], [300.0, 100.0])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [63])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [63])

    def test_no_entry_and_exit_same_bar(self):
        df = _extend(_flat(60), *_sell_climax_bars())
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool((sig["long_entry"] & sig["long_exit"]).any()))
        self.assertFalse(bool((sig["short_entry"] & sig["short_exit"]).any()))


class TestVolumeSpikeHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["vol_ma20"].iloc[100:].isna().any())
        self.assertFalse(sig["range_med20"].iloc[100:].isna().any())
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: no climax (range 10 < 15, volume 100).
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_lookahead_truncation(self):
        full = _flat(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("vol_ma20", "range_med20", "atr14"):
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
        import strategies.volume_spike as mod

        self.assertEqual(mod.SPEC.slug, "volume_spike")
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
