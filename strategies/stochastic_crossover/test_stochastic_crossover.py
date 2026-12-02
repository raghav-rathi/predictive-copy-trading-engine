"""Slow Stochastic crossover tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.stochastic_crossover import indicators, risk, signals
from strategies import registry
from strategies.backtest import run_backtest


def _frame(closes, highs=None, lows=None, vols=None, opens=None):
    closes = np.array(closes, dtype=float)
    n = len(closes)
    t = (1_700_000_000_000 + np.arange(n) * 3_600_000).astype("int64")
    h = np.array(highs, dtype=float) if highs is not None else closes + 0.5
    l = np.array(lows, dtype=float) if lows is not None else closes - 0.5
    o = np.array(opens, dtype=float) if opens is not None else np.concatenate([[closes[0]], closes[:-1]])
    v = np.array(vols, dtype=float) if vols is not None else np.full(n, 100.0)
    return pd.DataFrame({"t": t, "o": o, "h": h, "l": l, "c": closes, "v": v})


def _flat_frame(n=1400, close=100.0, hi=101.0, lo=99.0, vol=100.0):
    return _frame([close] * n, highs=[hi] * n, lows=[lo] * n,
                  vols=[vol] * n)


def _run(df):
    return signals.add_signals(indicators.add_indicators(df))


def _random_walk_frame(n=1500, seed=7):
    rng = np.random.default_rng(seed)
    rets = rng.normal(0.0005, 0.01, n)
    c = 100 * np.exp(np.cumsum(rets))
    o = np.concatenate([[c[0]], c[:-1]])
    return pd.DataFrame({
        "t": (1_700_000_000_000 + np.arange(n) * 3_600_000).astype("int64"),
        "o": o, "h": c + 0.5, "l": c - 0.5, "c": c,
        "v": np.full(n, 100.0),
    })


def _ramp_frame(n=30):
    """Linear ramp 10, 11, ... with h = c+1, l = c-1."""
    closes = list(range(10, 10 + n))
    return _frame(closes, highs=[c + 1 for c in closes],
                  lows=[c - 1 for c in closes])


def _dip_frame():
    """Flat 100 for 13 bars, dip to 90 for 1 bar, back to 100."""
    closes = [100.0] * 13 + [90.0] + [100.0] * 5
    return _frame(closes, highs=[c + 1 for c in closes],
                  lows=[c - 1 for c in closes])


class TestStochasticCrossover(unittest.TestCase):
    def test_registered(self):
        self.assertIn("stochastic_crossover", registry.REGISTRY)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)

    def test_signal_columns_no_nan(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertEqual(int(df[col].isna().sum()), 0)

    def test_indicator_columns_present(self):
        df = indicators.add_indicators(_random_walk_frame())
        for col in ("stoch_k", "stoch_d", "atr"):
            self.assertIn(col, df.columns)

    def test_stoch_math_on_ramp(self):
        # Linear ramp: fast %K is 100*14/15 = 93.3333 from bar 13 on,
        # so slow %K (SMA(3)) is 93.3333 from bar 15 and %D from bar 17.
        df = indicators.add_indicators(_ramp_frame())
        self.assertAlmostEqual(df["stoch_k"].iloc[15], 280 / 3, places=4)
        self.assertAlmostEqual(df["stoch_k"].iloc[19], 280 / 3, places=4)
        self.assertAlmostEqual(df["stoch_d"].iloc[17], 280 / 3, places=4)
        self.assertAlmostEqual(df["stoch_d"].iloc[19], 280 / 3, places=4)

    def test_fast_k_formula_on_dip(self):
        # Bar 13: fast %K = 100*(90-89)/(101-89) = 8.3333.
        # Bar 14/15: fast %K = 100*(100-89)/(101-89) = 91.6667.
        # Slow %K at bar 15 = mean(8.3333, 91.6667, 91.6667) = 63.8889.
        df = indicators.add_indicators(_dip_frame())
        self.assertAlmostEqual(df["stoch_k"].iloc[15], 575 / 9, places=4)

    def test_warmup_nans(self):
        df = indicators.add_indicators(_ramp_frame())
        self.assertTrue(df["stoch_k"].iloc[:15].isna().all())
        self.assertFalse(np.isnan(df["stoch_k"].iloc[15]))
        self.assertTrue(df["stoch_d"].iloc[:17].isna().all())
        self.assertFalse(np.isnan(df["stoch_d"].iloc[17]))

    def test_flat_range_nan(self):
        # h == l == c everywhere: HH == LL, fast %K undefined.
        closes = [100.0] * 60
        df = indicators.add_indicators(_frame(closes, highs=closes, lows=closes))
        self.assertTrue(df["stoch_k"].isna().all())
        self.assertTrue(df["stoch_d"].isna().all())

    def test_no_signals_on_fully_flat(self):
        closes = [100.0] * 60
        df = _run(_frame(closes, highs=closes, lows=closes))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(df[col].any())

    def test_stoch_range_0_100(self):
        df = indicators.add_indicators(_random_walk_frame())
        valid = df["stoch_k"].dropna()
        self.assertTrue(((valid >= 0) & (valid <= 100)).all())
        valid_d = df["stoch_d"].dropna()
        self.assertTrue(((valid_d >= 0) & (valid_d <= 100)).all())

    def test_slow_k_is_sma_of_fast_k(self):
        # Independent recomputation: rolling HH/LL, then SMA(3), SMA(3).
        df = _random_walk_frame()
        out = indicators.add_indicators(df)
        hh = df["h"].rolling(14, min_periods=14).max()
        ll = df["l"].rolling(14, min_periods=14).min()
        fast_k = 100 * (df["c"] - ll) / (hh - ll)
        expect_k = fast_k.rolling(3, min_periods=3).mean()
        expect_d = expect_k.rolling(3, min_periods=3).mean()
        pd.testing.assert_series_equal(out["stoch_k"], expect_k, check_names=False)
        pd.testing.assert_series_equal(out["stoch_d"], expect_d, check_names=False)

    def test_atr_positive(self):
        df = indicators.add_indicators(_random_walk_frame())
        valid = df["atr"].dropna()
        self.assertTrue((valid > 0).all())

    def test_long_entry_cross_below_20(self):
        rows = pd.DataFrame({"stoch_k": [10.0, 12.0, 18.0, 14.0],
                             "stoch_d": [15.0, 15.0, 15.0, 15.0]})
        df = signals.add_signals(rows)
        # Cross above at bar 2 (12 <= 15, then 18 > 15), k=18 < 20.
        self.assertTrue(df["long_entry"].iloc[2])
        self.assertFalse(df["long_entry"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[3])

    def test_long_entry_requires_k_below_20(self):
        rows = pd.DataFrame({"stoch_k": [10.0, 12.0, 25.0],
                             "stoch_d": [15.0, 15.0, 15.0]})
        df = signals.add_signals(rows)
        # Cross above at bar 2 but k=25 >= 20: no entry.
        self.assertFalse(df["long_entry"].any())

    def test_short_entry_cross_above_80(self):
        rows = pd.DataFrame({"stoch_k": [95.0, 90.0, 84.0],
                             "stoch_d": [85.0, 85.0, 85.0]})
        df = signals.add_signals(rows)
        # Cross below at bar 2 (90 >= 85, then 84 < 85), k=84 > 80.
        self.assertTrue(df["short_entry"].iloc[2])
        self.assertFalse(df["short_entry"].iloc[1])

    def test_short_entry_requires_k_above_80(self):
        rows = pd.DataFrame({"stoch_k": [95.0, 90.0, 78.0],
                             "stoch_d": [85.0, 85.0, 85.0]})
        df = signals.add_signals(rows)
        # Cross below at bar 2 but k=78 <= 80: no entry.
        self.assertFalse(df["short_entry"].any())

    def test_long_exit_on_cross_down(self):
        rows = pd.DataFrame({"stoch_k": [30.0, 35.0, 25.0],
                             "stoch_d": [28.0, 28.0, 28.0]})
        df = signals.add_signals(rows)
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertFalse(df["long_exit"].iloc[1])
        # A cross down is not a long entry.
        self.assertFalse(df["long_entry"].iloc[2])

    def test_short_exit_on_cross_up(self):
        rows = pd.DataFrame({"stoch_k": [20.0, 25.0, 35.0],
                             "stoch_d": [30.0, 30.0, 30.0]})
        df = signals.add_signals(rows)
        self.assertTrue(df["short_exit"].iloc[2])
        self.assertFalse(df["short_exit"].iloc[1])
        self.assertFalse(df["short_entry"].iloc[2])

    def test_long_entry_not_on_level_alone(self):
        # k stays above d the whole time: no cross, no entry.
        rows = pd.DataFrame({"stoch_k": [18.0, 18.0, 18.0],
                             "stoch_d": [15.0, 15.0, 15.0]})
        df = signals.add_signals(rows)
        self.assertFalse(df["long_entry"].any())

    def test_short_entry_not_on_level_alone(self):
        rows = pd.DataFrame({"stoch_k": [82.0, 82.0, 82.0],
                             "stoch_d": [85.0, 85.0, 85.0]})
        df = signals.add_signals(rows)
        self.assertFalse(df["short_entry"].any())

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        # Constant 100 with h=101/l=99: fast %K = 50 forever, k == d.
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())

    def test_entries_fire_on_random_walk(self):
        df = _run(_random_walk_frame())
        self.assertGreater(int(df["long_entry"].sum()), 0)
        self.assertGreater(int(df["short_entry"].sum()), 0)
        self.assertGreater(int(df["long_exit"].sum()), 0)
        self.assertGreater(int(df["short_exit"].sum()), 0)

    def test_exit_columns_direct(self):
        rows = pd.DataFrame({"stoch_k": [50.0, 60.0, 40.0],
                             "stoch_d": [55.0, 55.0, 55.0]})
        df = signals.add_signals(rows)
        # Bar 1: cross up (50 <= 55 -> 60 > 55) but k=60 >= 20: no entry,
        # yet it IS the short exit.
        self.assertTrue(df["short_exit"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[1])
        # Bar 2: cross down (60 >= 55 -> 40 < 55): the long exit.
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertFalse(df["short_entry"].iloc[2])

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.atr_window, 14)
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 2.5)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 120)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs)
        self.assertTrue(risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 30)

    def test_backtest_smoke(self):
        df = _run(_random_walk_frame())
        res = run_backtest(df, risk.RISK, coin="BTC", interval="1h",
                           warmup=risk.WARMUP, use_funding=False)
        m = res.metrics()
        self.assertIsInstance(m, dict)
        for key in ("trades", "win_rate", "net_pnl_usd", "sharpe",
                    "max_dd_pct", "expectancy_usd", "profit_factor",
                    "total_fees_usd"):
            self.assertIn(key, m)
        self.assertGreater(m["trades"], 0)

    def test_no_lookahead_flat(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = _run(_frame(closes))
        df2 = _run(_frame(closes + [300.0] * 50))
        for col in ("stoch_k", "stoch_d", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())


if __name__ == "__main__":
    unittest.main()
