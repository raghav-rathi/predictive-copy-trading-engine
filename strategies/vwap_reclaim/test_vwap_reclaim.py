"""VWAP reclaim tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.vwap_reclaim import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _mk(o, h, l, c, v=None):
    n = len(c)
    t = (T0 + np.arange(n) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {
            "t": t,
            "o": np.asarray(o, dtype=float),
            "h": np.asarray(h, dtype=float),
            "l": np.asarray(l, dtype=float),
            "c": np.asarray(c, dtype=float),
            "v": np.full(n, 100.0) if v is None else np.asarray(v, dtype=float),
        }
    )


def _flat(n_bars=70, c=105.0):
    """Flat bars: h=110, l=100, c=105 -- ATR 10."""
    return _mk([c] * n_bars, [110.0] * n_bars, [100.0] * n_bars, [c] * n_bars)


def _sig_frame(closes, vwaps, atr=2.0):
    """Hand-built indicator frame: signals need only c,
    vwap_day and atr14. o/h/l/v are filler."""
    n = len(closes)
    df = _mk(closes, closes, closes, closes)
    df["vwap_day"] = np.asarray(vwaps, dtype=float)
    df["atr14"] = float(atr)
    return df


def _long_scenario():
    """End-to-end long reclaim (bars 0-42, verified against
    the real indicators):
    - bars 0-23: flat at 100 (day 1, VWAP 100).
    - bars 24-27 (new day): drop to 97, VWAP resets to 97.
    - bars 28-41: sit at 97.2 below VWAP with high wicks
      (TP 99.73) pulling VWAP up from 97 to ~99.13.
    - bar 42: close 100.5, back above VWAP (~99.16), VWAP
      up ~+0.99 over 12 bars."""
    o, h, l, c = [], [], [], []
    for _ in range(24):
        o.append(100.0); h.append(101.0); l.append(99.0); c.append(100.0)
    for _ in range(4):
        o.append(98.0); h.append(99.0); l.append(95.0); c.append(97.0)
    for _ in range(14):
        o.append(97.0); h.append(106.0); l.append(96.0); c.append(97.2)
    o.append(99.0); h.append(101.0); l.append(98.0); c.append(100.5)
    return _mk(o, h, l, c)


def _short_scenario():
    """Mirror image of _long_scenario: flat 100, rise to
    103 on a new day, sit at 102.8 above VWAP with low
    wicks pulling VWAP down, then close 99.5 below VWAP
    on bar 42."""
    o, h, l, c = [], [], [], []
    for _ in range(24):
        o.append(100.0); h.append(101.0); l.append(99.0); c.append(100.0)
    for _ in range(4):
        o.append(102.0); h.append(105.0); l.append(101.0); c.append(103.0)
    for _ in range(14):
        o.append(103.0); h.append(104.0); l.append(94.0); c.append(102.8)
    o.append(101.0); h.append(102.0); l.append(99.0); c.append(99.5)
    return _mk(o, h, l, c)


class TestVwapReclaimIndicators(unittest.TestCase):
    def test_vwap_hand_checked_equal_volume(self):
        # TPs 100, 110, 90 at equal volume: VWAP 100, then
        # (100+110)/2 = 105, then (100+110+90)/3 = 100.
        df = _mk(
            [100.0, 110.0, 90.0],
            [101.0, 111.0, 91.0],
            [99.0, 109.0, 89.0],
            [100.0, 110.0, 90.0],
        )
        ind = indicators.add_indicators(df)
        self.assertAlmostEqual(ind["vwap_day"].iloc[0], 100.0)
        self.assertAlmostEqual(ind["vwap_day"].iloc[1], 105.0)
        self.assertAlmostEqual(ind["vwap_day"].iloc[2], 100.0)

    def test_vwap_volume_weighted(self):
        # Volumes 100, 300, 100 with TPs 100, 110, 90:
        # bar 1: (100*100 + 110*300)/400 = 107.5
        # bar 2: (10000 + 33000 + 90*100)/500 = 104.0
        df = _mk(
            [100.0, 110.0, 90.0],
            [101.0, 111.0, 91.0],
            [99.0, 109.0, 89.0],
            [100.0, 110.0, 90.0],
            v=[100.0, 300.0, 100.0],
        )
        ind = indicators.add_indicators(df)
        self.assertAlmostEqual(ind["vwap_day"].iloc[0], 100.0)
        self.assertAlmostEqual(ind["vwap_day"].iloc[1], 107.5)
        self.assertAlmostEqual(ind["vwap_day"].iloc[2], 104.0)

    def test_vwap_resets_at_midnight(self):
        # 24 flat bars at 100 (day 1), then one bar at 50
        # (day 2 00:00): VWAP restarts from that bar's TP.
        df = _mk(
            [100.0] * 24 + [50.0],
            [101.0] * 24 + [51.0],
            [99.0] * 24 + [49.0],
            [100.0] * 24 + [50.0],
        )
        ind = indicators.add_indicators(df)
        self.assertAlmostEqual(ind["vwap_day"].iloc[23], 100.0)
        self.assertAlmostEqual(ind["vwap_day"].iloc[24], 50.0)

    def test_vwap_slope12_hand_checked(self):
        # VWAP steps 100 -> 101 -> 102 ... : slope12 at
        # bar 12 is vwap[12] - vwap[0] = 12.
        n = 20
        closes = [100.0 + i for i in range(n)]
        df = _mk(closes, [x + 1 for x in closes], [x - 1 for x in closes], closes)
        ind = indicators.add_indicators(df)
        # VWAP on a single day with equal volume is the
        # running mean of TP (= close here): mean of
        # 100..112 = 106 at bar 12, mean of 100 = 100.
        self.assertAlmostEqual(ind["vwap_day"].iloc[12], 106.0)
        self.assertAlmostEqual(ind["vwap_slope12"].iloc[12], 6.0)
        self.assertTrue(pd.isna(ind["vwap_slope12"].iloc[11]))

    def test_atr14_hand_checked_flat(self):
        # Flat h=110, l=100, c=105: every true range is 10,
        # so Wilder ATR(14) is 10.0 from its first valid
        # bar (13).
        ind = indicators.add_indicators(_flat(70))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)


class TestVwapReclaimSignals(unittest.TestCase):
    def test_long_reclaim_end_to_end(self):
        sig = signals.add_signals(indicators.add_indicators(_long_scenario()))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [42])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])
        # The long entry is also the short exit (opposite
        # reclaim closes a short).
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [42])

    def test_short_reclaim_end_to_end(self):
        sig = signals.add_signals(indicators.add_indicators(_short_scenario()))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [42])
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [42])

    def test_long_reclaim_hand_built(self):
        # VWAP flat at 100, ATR 2: 6 bars at 97, then a
        # close at 101 back above VWAP.
        closes = [100.0] * 24 + [97.0] * 6 + [101.0]
        sig = signals.add_signals(_sig_frame(closes, [100.0] * len(closes)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [30])

    def test_run_too_short_fails(self):
        # Only 5 bars below VWAP before the cross above:
        # the >= 6-bar run is not met.
        closes = [100.0] * 24 + [97.0] * 5 + [101.0]
        sig = signals.add_signals(_sig_frame(closes, [100.0] * len(closes)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_falling_vwap_blocks_long(self):
        # VWAP falls 1/bar (110 -> 79); price reclaims
        # above it after 6 bars below, but the 12-bar
        # slope is -12, far below the -0.1 x ATR (-0.2)
        # tolerance: no entry.
        n = 31
        vwaps = [110.0 - i for i in range(n)]
        closes = [100.0] * 24 + [vwaps[i] - 3 for i in range(24, 30)] + [vwaps[30] + 1]
        sig = signals.add_signals(_sig_frame(closes, vwaps))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_rising_vwap_blocks_short(self):
        # Mirror: VWAP rises 1/bar; price reclaims below
        # it after 6 bars above, but the 12-bar slope is
        # +12, above the +0.1 x ATR tolerance: no entry.
        n = 31
        vwaps = [90.0 + i for i in range(n)]
        closes = [100.0] * 24 + [vwaps[i] + 3 for i in range(24, 30)] + [vwaps[30] - 1]
        sig = signals.add_signals(_sig_frame(closes, vwaps))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_exit_is_opposite_reclaim(self):
        # Long at bar 30 (flat VWAP 100), then a short
        # reclaim at bar 37: 6 bars at 101, close 99.
        closes = [100.0] * 24 + [97.0] * 6 + [101.0] * 7 + [99.0]
        sig = signals.add_signals(_sig_frame(closes, [100.0] * len(closes)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [30])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [37])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [37])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [30])

    def test_no_cross_no_entry(self):
        # 10 bars below VWAP, never crossing back: nothing.
        closes = [100.0] * 24 + [97.0] * 10
        sig = signals.add_signals(_sig_frame(closes, [100.0] * len(closes)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [])

    def test_cross_without_prior_run_fails(self):
        # Close sits ON VWAP (100) for 6 bars, then jumps
        # above: crossed_above fires but the run was not
        # strictly below VWAP, so no entry.
        closes = [100.0] * 30 + [101.0]
        sig = signals.add_signals(_sig_frame(closes, [100.0] * len(closes)))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])


class TestVwapReclaimHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["vwap_day"].iloc[100:].isna().any())
        self.assertFalse(sig["vwap_slope12"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: close == VWAP, so no run and no cross.
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_lookahead_truncation(self):
        full = _flat(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("vwap_day", "atr14", "vwap_slope12"):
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
        import strategies.vwap_reclaim as mod

        self.assertEqual(mod.SPEC.slug, "vwap_reclaim")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertEqual(risk.RISK.target_atr_mult, 3.0)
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
