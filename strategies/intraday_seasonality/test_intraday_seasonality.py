"""Intraday seasonality tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.intraday_seasonality import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday, hour 0)


def _mk(closes):
    c = np.asarray(closes, dtype=float)
    n = len(c)
    t = (T0 + np.arange(n) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {"t": t, "o": c, "h": c, "l": c, "c": c, "v": np.full(n, 100.0)}
    )


def _patterned(n_bars=600):
    """Close grows by exp(0.001) only on hour-5 bars.

    Log return is ln(1.001) on hour-5 bars and 0 elsewhere, so
    hour 5 has the highest trailing mean return (rank 1) and
    every other hour ties at 0. With method="first" ties break
    by hour order: top-6 = {0,1,2,3,4,5}, bottom-6 = {18..23}.
    """
    c = np.empty(n_bars)
    acc = 0.0
    for i in range(n_bars):
        if i % 24 == 5:
            acc += np.log(1.001)
        c[i] = 100.0 * np.exp(acc)
    return _mk(c)


def _flat(n_bars=600, c=100.0):
    return _mk([c] * n_bars)


class TestSeasonalityIndicators(unittest.TestCase):
    def test_hour_and_hour_next(self):
        ind = indicators.add_indicators(_flat(50))
        self.assertEqual(ind["hour"].iloc[:27].tolist(), list(range(24)) + [0, 1, 2])
        self.assertEqual(ind["hour_next"].iloc[23], 0)
        self.assertEqual(ind["hour_next"].iloc[24], 1)
        self.assertTrue(((ind["hour_next"] - ind["hour"]) % 24 == 1).all())

    def test_hour_mean_hand_checked(self):
        ind = indicators.add_indicators(_patterned())
        # 10th hour-5 bar is bar 221: mean = ln(1.001) exactly.
        self.assertTrue(pd.isna(ind["hour_mean_5"].iloc[197]))  # only 9 values
        self.assertAlmostEqual(ind["hour_mean_5"].iloc[221], np.log(1.001))
        # Hour 0's first return is NaN (bar 0 has no predecessor),
        # so its 10th valid value lands at bar 240, not 216.
        self.assertTrue(pd.isna(ind["hour_mean_0"].iloc[221]))
        self.assertAlmostEqual(ind["hour_mean_0"].iloc[240], 0.0)

    def test_hour_rank_hand_checked(self):
        ind = indicators.add_indicators(_patterned())
        # Hour 5 is the only strong hour: rank 1 wherever it is
        # the current hour (bar 221 is an hour-5 bar).
        self.assertAlmostEqual(ind["hour_rank"].iloc[221], 1.0)
        self.assertAlmostEqual(ind["hour_rank"].iloc[245], 1.0)
        # At bar 240 (hour 0) the tie at 0.0 breaks by hour order:
        # hour 5 rank 1, hour 0 rank 2.
        self.assertAlmostEqual(ind["hour_rank"].iloc[240], 2.0)
        # hour_mean is the trailing mean of the current hour.
        self.assertAlmostEqual(ind["hour_mean"].iloc[245], np.log(1.001))
        self.assertAlmostEqual(ind["hour_mean"].iloc[240], 0.0)

    def test_ranks_valid_and_complete_after_warmup(self):
        ind = indicators.add_indicators(_patterned())
        self.assertTrue(ind["hour_rank"].iloc[240:].notna().all())
        self.assertEqual(ind["hour_rank"].iloc[240:].min(), 1.0)
        self.assertEqual(ind["hour_rank"].iloc[240:].max(), 24.0)

    def test_flat_ties_break_by_hour_order(self):
        ind = indicators.add_indicators(_flat())
        # All means are 0.0, so ranks follow hour order.
        self.assertEqual(ind["hour_rank"].iloc[240:246].tolist(),
                         [1.0, 2.0, 3.0, 4.0, 5.0, 6.0])

    def test_min_periods_correction(self):
        # The brief's min_periods=240 can never fire (at most 30
        # non-NaN values per 720-bar window per hour); the shipped
        # value is 10 and it does produce values.
        self.assertEqual(indicators.MIN_PERIODS, 10)
        ind = indicators.add_indicators(_patterned())
        self.assertFalse(ind["hour_mean_5"].iloc[240:].isna().any())


class TestSeasonalitySignals(unittest.TestCase):
    def test_long_entry_fires_before_top6_run(self):
        sig = signals.add_signals(indicators.add_indicators(_patterned()))
        # Hour-23 bars: next hour 0 is in the top-6, hour 23 is
        # not -- entry fires every 24 bars from bar 263.
        self.assertEqual(
            sig.index[(sig["long_entry"]) & (sig.index >= 240) & (sig.index < 300)].tolist(),
            [263, 287],
        )

    def test_long_exit_fires_when_top6_run_ends(self):
        sig = signals.add_signals(indicators.add_indicators(_patterned()))
        # Hour-5 bars: current hour in top-6, next hour 6 is not.
        self.assertEqual(
            sig.index[(sig["long_exit"]) & (sig.index >= 240) & (sig.index < 300)].tolist(),
            [245, 269, 293],
        )

    def test_short_entry_and_exit_mirror_bottom6(self):
        sig = signals.add_signals(indicators.add_indicators(_patterned()))
        # Hour-17 bars: next hour 18 is in the bottom-6, hour 17 not.
        self.assertEqual(
            sig.index[(sig["short_entry"]) & (sig.index >= 240) & (sig.index < 300)].tolist(),
            [257, 281],
        )
        # Hour-23 bars: current hour in bottom-6, next hour 0 is not.
        self.assertEqual(
            sig.index[(sig["short_exit"]) & (sig.index >= 240) & (sig.index < 300)].tolist(),
            [263, 287],
        )

    def test_no_entry_while_inside_the_run(self):
        sig = signals.add_signals(indicators.add_indicators(_patterned()))
        # Hour-4 bars: next hour 5 is in the top-6 but hour 4 is
        # too -- no entry (the position is already on).
        self.assertFalse(bool(sig["long_entry"].iloc[244]))
        self.assertFalse(bool(sig["long_entry"].iloc[268]))

    def test_no_signals_before_first_mean_valid(self):
        sig = signals.add_signals(indicators.add_indicators(_patterned()))
        self.assertFalse(
            bool(sig[["long_entry", "short_entry", "long_exit", "short_exit"]]
                 .iloc[:217].any().any())
        )

    def test_partial_validity_exits_are_documented(self):
        # Before all 24 means are valid, an hour whose mean is
        # already valid can rank in the top-6 while the next
        # hour's mean is still NaN, so an exit fires (bar 217:
        # hour 1 valid, hour 2 not yet). Harmless -- the harness
        # ignores exits with no position, and WARMUP=780 means
        # none of this reaches the backtest -- but it must be
        # boolean and must not be an entry.
        sig = signals.add_signals(indicators.add_indicators(_patterned()))
        self.assertTrue(bool(sig["long_exit"].iloc[217]))
        self.assertFalse(bool(sig["long_entry"].iloc[217]))

    def test_top_k_parameter_changes_the_sets(self):
        ind = indicators.add_indicators(_patterned())
        sig3 = signals.add_signals(ind, top_k=3)
        # Top-3 = {5, 0, 1}: hour-4 bars now enter (next hour 5
        # in, current hour 4 out).
        self.assertEqual(sig3.index[sig3["long_entry"]].tolist()[:2], [244, 263])


class TestSeasonalityHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_nan_close_no_crash(self):
        df = _flat(300)
        df.loc[50, "c"] = np.nan
        sig = signals.add_signals(indicators.add_indicators(df))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_no_lookahead_truncation(self):
        full = _patterned(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (240, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("hour", "hour_rank", "hour_mean", "hour_mean_5"):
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

    def test_registration_imports_cleanly(self):
        import strategies.intraday_seasonality as mod

        self.assertEqual(mod.SPEC.slug, "intraday_seasonality")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 24)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs and risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 780)


if __name__ == "__main__":
    unittest.main()
