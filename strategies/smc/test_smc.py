"""Smart Money Concepts tests. Network-free, synthetic data only.

The main scenario is a hand-built 31-bar frame whose pivots,
structure flips, order blocks and retests were computed by hand:

    bar  3: swing-low pivot (l=95), confirmed bar 5
    bar  8: swing-high pivot (h=101), confirmed bar 10
    bar 11: close 102 > 101 with structure still unknown -> sets
            structure to +1 silently (no BOS, no OB)
    bar 13: swing-high pivot (h=103), confirmed bar 15
    bar 16: close 103.5 > 103, prev close 102.1 -> bullish BOS;
            OB = bar 15 down candle [102.1, 102.4]
    bar 17: close 102.3 back inside the OB -> long_entry
    bar 18: close 102.2 inside the OB again -> NO re-fire;
            swing high at 16 (h=104) confirms here
    bar 17: also a swing-low pivot (l=101.5), confirmed bar 19
    bar 21: close 94.5 < 101.5 -> bearish CHoCH, structure flips
            to -1; OB = bar 19 up candle [102.2, 102.4]
    bar 22: close 102.3 inside the OB -> short_entry
    bar 23: close 102.3 inside the OB again -> NO re-fire
    bar 24: close 104.5 > 104 -> bullish CHoCH, structure flips
            to +1; OB = bar 21 down candle [94.5, 102.2]
    bar 24: swing-high pivot (h=105), confirmed bar 26
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.smc import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _df(o, h, l, c):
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


def _scenario_df():
    o = [100, 100, 100, 100, 96, 97, 98, 99, 100, 101, 100.5, 100,
         102, 102.2, 102.8, 102.4, 102.1, 103.5, 102.3, 102.2, 102.4,
         102.2, 94.5, 102.3, 102.3, 104.5, 104.5, 104.4, 104.4, 104.4, 104.4]
    h = [100.5, 100.5, 100.5, 100.5, 97, 98, 99, 100, 101, 100.5, 100,
         102.5, 102.5, 103, 102.8, 102.5, 104, 103.5, 102.6, 102.5, 102.4,
         102.2, 102.3, 102.4, 105, 104.6, 104.5, 104.5, 104.5, 104.5, 104.5]
    l = [99.5, 99.5, 99.5, 95, 96, 96.5, 97.5, 98.5, 99.5, 100, 99.5,
         100, 101.2, 102, 102.2, 102, 102.1, 101.5, 102, 102, 102,
         94, 94, 102.2, 102, 104, 104, 104.3, 104.3, 104.3, 104.3]
    c = [100, 100, 100, 96, 97, 98, 99, 100, 101, 100.5, 100, 102,
         102.2, 102.8, 102.4, 102.1, 103.5, 102.3, 102.2, 102.4, 102.2,
         94.5, 102.3, 102.3, 104.5, 104.5, 104.4, 104.4, 104.4, 104.4, 104.4]
    return _df(o, h, l, c)


def _flat_df(n_bars=504, seed=1):
    """Noisy flat 100.0 closes, hourly bars from a Sunday."""
    rng = np.random.default_rng(seed)
    c = 100.0 + rng.normal(0, 0.2, n_bars).cumsum()
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + rng.uniform(0.1, 0.5, n_bars)
    l = np.minimum(o, c) - rng.uniform(0.1, 0.5, n_bars)
    t = (T0 + np.arange(n_bars) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {"t": t, "o": o, "h": h, "l": l, "c": c, "v": np.full(n_bars, 100.0)}
    )


def _idx(s):
    return s.index[s].tolist()


class TestSmc(unittest.TestCase):
    def test_swing_high_pivot_confirms_with_two_bar_lag(self):
        # Pivot high at bar 3 (103 > 101, 102, 102, 101); it is only
        # knowable once bar 5 closes.
        df = _df(
            [99.5, 100.5, 101.5, 102.5, 102.5, 101.5, 100.5, 100, 100, 100, 100, 100],
            [100, 101, 102, 103, 102, 101, 100, 100, 100, 100, 100, 100],
            [99, 100, 101, 102, 101, 100, 99, 99, 99, 99, 99, 99],
            [100, 101, 102, 103, 102, 101, 100, 100, 100, 100, 100, 100],
        )
        ind = indicators.add_indicators(df)
        self.assertTrue(pd.isna(ind["swing_high"].iloc[4]))
        self.assertEqual(ind["swing_high"].iloc[5], 103)
        self.assertEqual(ind["swing_high"].iloc[11], 103)
        self.assertTrue(ind["swing_low"].isna().all())
        self.assertFalse(ind["bos_bull"].any())
        self.assertFalse(ind["choch_bull"].any())

    def test_swing_low_pivot_confirms_with_two_bar_lag(self):
        # Mirror image: pivot low at bar 3 (97 < 99, 98, 98, 99).
        df = _df(
            [100.5, 99.5, 98.5, 97.5, 97.5, 98.5, 99.5, 100, 100, 100, 100, 100],
            [101, 100, 99, 98, 99, 100, 101, 101, 101, 101, 101, 101],
            [100, 99, 98, 97, 98, 99, 100, 100, 100, 100, 100, 100],
            [100, 99, 98, 97, 98, 99, 100, 100, 100, 100, 100, 100],
        )
        ind = indicators.add_indicators(df)
        self.assertTrue(pd.isna(ind["swing_low"].iloc[4]))
        self.assertEqual(ind["swing_low"].iloc[5], 97)
        self.assertEqual(ind["swing_low"].iloc[11], 97)
        self.assertTrue(ind["swing_high"].isna().all())

    def test_first_break_sets_structure_silently(self):
        ind = indicators.add_indicators(_scenario_df())
        self.assertEqual(int(ind["struct"].iloc[10]), 0)
        self.assertEqual(int(ind["struct"].iloc[11]), 1)
        # Bar 11 is NOT a BOS: there was no prevailing trend yet.
        self.assertFalse(bool(ind["bos_bull"].iloc[11]))
        self.assertFalse(bool(ind["choch_bull"].iloc[11]))
        self.assertEqual(int(ind["ob_dir"].iloc[11]), 0)

    def test_bos_vs_choch_classification(self):
        ind = indicators.add_indicators(_scenario_df())
        self.assertEqual(_idx(ind["bos_bull"]), [16])
        self.assertEqual(_idx(ind["choch_bear"]), [21])
        self.assertEqual(_idx(ind["choch_bull"]), [24])
        self.assertEqual(_idx(ind["bos_bear"]), [])
        # Structure path: unknown -> up -> down -> up.
        self.assertEqual(int(ind["struct"].iloc[15]), 1)
        self.assertEqual(int(ind["struct"].iloc[21]), -1)
        self.assertEqual(int(ind["struct"].iloc[24]), 1)

    def test_swing_levels_track_most_recent_pivot(self):
        ind = indicators.add_indicators(_scenario_df())
        self.assertTrue(pd.isna(ind["swing_high"].iloc[9]))
        self.assertEqual(ind["swing_high"].iloc[10], 101)
        self.assertEqual(ind["swing_high"].iloc[15], 103)
        self.assertEqual(ind["swing_high"].iloc[18], 104)
        self.assertEqual(ind["swing_high"].iloc[26], 105)
        self.assertTrue(pd.isna(ind["swing_low"].iloc[4]))
        self.assertEqual(ind["swing_low"].iloc[5], 95)
        # Bar 17 forms a lower swing low (101.5), confirmed bar 19.
        self.assertEqual(ind["swing_low"].iloc[18], 95)
        self.assertEqual(ind["swing_low"].iloc[19], 101.5)

    def test_ob_identification(self):
        ind = indicators.add_indicators(_scenario_df())
        # Bullish BOS at 16: last down candle is bar 15.
        self.assertEqual(ind["ob_low"].iloc[16], 102.1)
        self.assertEqual(ind["ob_high"].iloc[16], 102.4)
        self.assertEqual(int(ind["ob_dir"].iloc[16]), 1)
        # Bearish CHoCH at 21: last up candle is bar 19.
        self.assertEqual(ind["ob_low"].iloc[21], 102.2)
        self.assertEqual(ind["ob_high"].iloc[21], 102.4)
        self.assertEqual(int(ind["ob_dir"].iloc[21]), -1)
        # Bullish CHoCH at 24: last down candle is bar 21.
        self.assertEqual(ind["ob_low"].iloc[24], 94.5)
        self.assertEqual(ind["ob_high"].iloc[24], 102.2)
        self.assertEqual(int(ind["ob_dir"].iloc[24]), 1)

    def test_retest_entry_fires_once_per_event(self):
        sig = signals.add_signals(indicators.add_indicators(_scenario_df()))
        self.assertEqual(_idx(sig["long_entry"]), [17])
        self.assertEqual(_idx(sig["short_entry"]), [22])
        # Bars 18 and 23 also close inside their zones, after the
        # first retest consumed the event: no re-fire.
        self.assertFalse(bool(sig["long_entry"].iloc[18]))
        self.assertFalse(bool(sig["short_entry"].iloc[23]))

    def test_exits_on_choch(self):
        sig = signals.add_signals(indicators.add_indicators(_scenario_df()))
        self.assertEqual(_idx(sig["long_exit"]), [21])
        self.assertEqual(_idx(sig["short_exit"]), [24])

    def test_retest_window_boundary(self):
        # Hand-built indicator frame: one bullish event at bar 10
        # with OB [99.0, 99.5]. A close inside the zone at bar 30
        # (exactly 20 bars later) fires; at bar 31 (21 bars) it
        # does not.
        def _frame(retest_bar):
            n = 40
            df = _flat_df(n)
            for col in ("bos_bull", "bos_bear", "choch_bull", "choch_bear"):
                df[col] = False
            df["ob_high"] = np.nan
            df["ob_low"] = np.nan
            df["ob_dir"] = 0
            df.loc[10, "bos_bull"] = True
            df.loc[10, "ob_dir"] = 1
            df.loc[10, "ob_low"] = 99.0
            df.loc[10, "ob_high"] = 99.5
            df["c"] = 100.0
            df.loc[retest_bar, "c"] = 99.2
            return df

        sig = signals.add_signals(_frame(30))
        self.assertEqual(_idx(sig["long_entry"]), [30])
        sig = signals.add_signals(_frame(31))
        self.assertEqual(_idx(sig["long_entry"]), [])

    def test_entry_variant_flags(self):
        sig = signals.add_signals(
            indicators.add_indicators(_scenario_df()), bos_entries=False
        )
        # Long entry at 17 comes from the BOS at 16: gone.
        self.assertEqual(_idx(sig["long_entry"]), [])
        # Short entry at 22 comes from the CHoCH at 21: kept.
        self.assertEqual(_idx(sig["short_entry"]), [22])
        sig = signals.add_signals(
            indicators.add_indicators(_scenario_df()), choch_entries=False
        )
        self.assertEqual(_idx(sig["long_entry"]), [17])
        self.assertEqual(_idx(sig["short_entry"]), [])
        # Exits are unaffected by the entry variants.
        self.assertEqual(_idx(sig["long_exit"]), [21])
        self.assertEqual(_idx(sig["short_exit"]), [24])

    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat_df(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_no_lookahead_truncation(self):
        full = _scenario_df()
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        ind_cols = (
            "swing_high", "swing_low", "struct", "bos_bull", "bos_bear",
            "choch_bull", "choch_bear", "ob_high", "ob_low", "ob_dir",
            "atr14",
        )
        sig_cols = ("long_entry", "short_entry", "long_exit", "short_exit")
        for j in (5, 10, 16, 21, 24, 30):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ind_cols:
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in sig_cols:
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_flat_df(5)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.smc as mod

        self.assertEqual(mod.SPEC.slug, "smc")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 48)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs and risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 50)


if __name__ == "__main__":
    unittest.main()
