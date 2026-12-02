"""EMA crossover with trend filter tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.ema_crossover import indicators, risk, signals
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


def _rise_frame():
    """Flat 100 for 60 bars, then +0.5 per bar for 40 bars."""
    closes = [100.0] * 60 + [100.0 + 0.5 * i for i in range(1, 41)]
    return _frame(closes)


def _fall_frame():
    """Flat 100 for 60 bars, then -0.5 per bar for 40 bars."""
    closes = [100.0] * 60 + [100.0 - 0.5 * i for i in range(1, 41)]
    return _frame(closes)


def _ema_recursive(closes, n):
    """Hand-rolled EMA definition: y0 = x0, y_t = a*x_t + (1-a)*y_{t-1}."""
    alpha = 2.0 / (n + 1)
    y = closes[0]
    out = [y]
    for x in closes[1:]:
        y = alpha * x + (1 - alpha) * y
        out.append(y)
    return out


class TestEmaCrossover(unittest.TestCase):
    def test_registered(self):
        self.assertIn("ema_crossover", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["ema_crossover"]
        self.assertEqual(spec.slug, "ema_crossover")
        self.assertEqual(spec.warmup_bars, 60)
        self.assertIn("EMA(50)", spec.description)
        self.assertIn("primerankacademy", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_ema_math_hand_computed(self):
        closes = [100, 102, 101, 103, 105, 104, 106, 108, 107, 109,
                  111, 110, 112, 114, 113, 115, 117, 116, 118, 120, 122]
        df = indicators.add_indicators(_frame(closes))
        # EMA(9) is NaN until bar 8, but its first valid value is the
        # recursion run from bar 0 (alpha = 0.2).
        expect_fast = _ema_recursive([float(x) for x in closes], 9)
        self.assertAlmostEqual(df["ema_fast"].iloc[8], expect_fast[8], places=6)
        self.assertAlmostEqual(df["ema_fast"].iloc[19], expect_fast[19], places=6)
        # EMA(21) is NaN until bar 20 (min_periods=21).
        self.assertTrue(df["ema_slow"].iloc[:20].isna().all())
        expect_slow = _ema_recursive([float(x) for x in closes], 21)
        self.assertAlmostEqual(df["ema_slow"].iloc[20], expect_slow[20], places=6)

    def test_ema_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["ema_fast"].iloc[:8].isna().all())
        self.assertFalse(np.isnan(df["ema_fast"].iloc[8]))
        self.assertTrue(df["ema_slow"].iloc[:20].isna().all())
        self.assertFalse(np.isnan(df["ema_slow"].iloc[20]))
        self.assertTrue(df["ema_trend"].iloc[:49].isna().all())
        self.assertFalse(np.isnan(df["ema_trend"].iloc[49]))

    def test_ema_flat_series(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertAlmostEqual(df["ema_fast"].iloc[100], 100.0)
        self.assertAlmostEqual(df["ema_slow"].iloc[100], 100.0)
        self.assertAlmostEqual(df["ema_trend"].iloc[100], 100.0)

    def test_ema_ordering_on_trend(self):
        df = indicators.add_indicators(_rise_frame())
        # On a steady rise the fast EMA leads the slow, which leads
        # the 50-bar trend EMA.
        self.assertGreater(df["ema_fast"].iloc[-1], df["ema_slow"].iloc[-1])
        self.assertGreater(df["ema_slow"].iloc[-1], df["ema_trend"].iloc[-1])

    def test_atr_column(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertIn("atr", df.columns)
        self.assertTrue(df["atr"].iloc[:13].isna().all())
        self.assertFalse(np.isnan(df["atr"].iloc[13]))
        self.assertTrue((df["atr"].iloc[14:] > 0).all())

    def test_long_entry_on_cross_with_trend(self):
        # After 60 flat bars all EMAs sit at 100. At bar 60 the
        # close rises to 100.5: EMA(9)=100.10 crosses above
        # EMA(21)=100.05, and the close is above EMA(50)=100.02.
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:60].any())
        self.assertTrue(df["long_entry"].iloc[60])
        self.assertAlmostEqual(df["ema_fast"].iloc[60], 100.10, places=6)
        self.assertAlmostEqual(df["ema_slow"].iloc[60], 100.0454545, places=6)
        self.assertGreater(df["c"].iloc[60], df["ema_trend"].iloc[60])

    def test_long_entry_only_on_cross_bar(self):
        df = _run(_rise_frame())
        # Fast stays above slow for the whole rise; only the first
        # crossing bar enters.
        self.assertEqual(int(df["long_entry"].sum()), 1)

    def test_short_entry_on_cross_with_trend(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:60].any())
        self.assertTrue(df["short_entry"].iloc[60])
        self.assertLess(df["c"].iloc[60], df["ema_trend"].iloc[60])

    def test_short_entry_only_on_cross_bar(self):
        df = _run(_fall_frame())
        self.assertEqual(int(df["short_entry"].sum()), 1)

    def test_trend_filter_blocks_countertrend_cross(self):
        # Direct frame: fast crosses down while the close is ABOVE
        # the trend EMA (row 3), and crosses up while the close is
        # BELOW the trend EMA (row 5). The plain ema_cross system
        # would trade both; this one trades neither.
        rows = pd.DataFrame([
            dict(c=101.0, ema_fast=100.0, ema_slow=100.0, ema_trend=100.0),
            dict(c=102.0, ema_fast=101.0, ema_slow=100.0, ema_trend=100.0),
            dict(c=103.0, ema_fast=102.0, ema_slow=100.0, ema_trend=100.0),
            dict(c=101.0, ema_fast=99.0, ema_slow=100.0, ema_trend=100.0),
            dict(c=99.0, ema_fast=98.0, ema_slow=100.0, ema_trend=100.0),
            dict(c=99.0, ema_fast=101.0, ema_slow=100.0, ema_trend=100.0),
        ])
        df = signals.add_signals(rows)
        # Row 1: cross up + close above trend -> long entry.
        self.assertTrue(df["long_entry"].iloc[1])
        # Row 3: cross down but close above trend -> NO short entry.
        self.assertFalse(df["short_entry"].iloc[3])
        # Row 5: cross up but close below trend -> NO long entry.
        self.assertFalse(df["long_entry"].iloc[5])
        # The blocked row-3 cross IS still a long exit (exits are
        # unfiltered): a long that sees the fast/slow cross down
        # exits even while price sits above the trend line.
        self.assertTrue(df["long_exit"].iloc[3])
        # Row 5 cross up is a short exit, also unfiltered.
        self.assertTrue(df["short_exit"].iloc[5])

    def test_exit_columns_direct(self):
        rows = pd.DataFrame([
            dict(c=100.0, ema_fast=100.0, ema_slow=100.0, ema_trend=100.0),
            dict(c=100.0, ema_fast=102.0, ema_slow=100.0, ema_trend=99.0),
            dict(c=100.0, ema_fast=101.0, ema_slow=100.0, ema_trend=99.0),
            dict(c=100.0, ema_fast=99.0, ema_slow=100.0, ema_trend=99.0),
            dict(c=100.0, ema_fast=98.0, ema_slow=100.0, ema_trend=101.0),
        ])
        df = signals.add_signals(rows)
        # Cross down at row 3 -> long exit; cross up at row 1 -> short exit.
        self.assertTrue(df["short_exit"].iloc[1])
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertFalse(df["long_exit"].iloc[1])
        self.assertFalse(df["short_exit"].iloc[3])
        # Row 1 is also a long entry (cross up + close 100 > trend 99).
        self.assertTrue(df["long_entry"].iloc[1])
        # Row 3 is NOT a short entry (close 100 > trend 99).
        self.assertFalse(df["short_entry"].iloc[3])

    def test_no_entry_before_trend_ema(self):
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:49].any())
        self.assertFalse(df["short_entry"].iloc[:49].any())

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["long_exit"].any())
        self.assertFalse(df["short_exit"].any())

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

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
        self.assertEqual(risk.WARMUP, 60)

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
        for col in ("ema_fast", "ema_slow", "ema_trend",
                    "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["ema_trend"].isna().all())


if __name__ == "__main__":
    unittest.main()
