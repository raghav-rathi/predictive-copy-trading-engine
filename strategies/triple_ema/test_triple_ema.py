"""Triple Exponential Moving Average (TEMA) tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.triple_ema import indicators, risk, signals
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
    """Flat 100 for 320 bars, then +0.5 per bar for 40 bars."""
    closes = [100.0] * 320 + [100.0 + 0.5 * i for i in range(1, 41)]
    return _frame(closes)


def _fall_frame():
    """Flat 100 for 320 bars, then -0.5 per bar for 40 bars."""
    closes = [100.0] * 320 + [100.0 - 0.5 * i for i in range(1, 41)]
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


def _ema_level(values, n):
    """One EMA level the way pandas ewm(min_periods=n) does it:
    NaN inputs are skipped, recursion starts at the first valid
    input, output is NaN until n valid inputs have been seen."""
    import math
    alpha = 2.0 / (n + 1)
    out = [math.nan] * len(values)
    state = None
    count = 0
    for i, x in enumerate(values):
        if x is None or (isinstance(x, float) and math.isnan(x)):
            continue
        state = x if state is None else alpha * x + (1 - alpha) * state
        count += 1
        if count >= n:
            out[i] = state
    return out


def _tema_recursive(closes, n):
    e1 = _ema_level(closes, n)
    e2 = _ema_level(e1, n)
    e3 = _ema_level(e2, n)
    return [3 * a - 3 * b + c if not (a != a or b != b or c != c)
            else float("nan") for a, b, c in zip(e1, e2, e3)]


class TestTripleEma(unittest.TestCase):
    def test_registered(self):
        self.assertIn("triple_ema", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["triple_ema"]
        self.assertEqual(spec.slug, "triple_ema")
        self.assertEqual(spec.warmup_bars, 320)
        self.assertIn("TEMA", spec.description)
        self.assertIn("investopedia", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_tema_math_hand_computed(self):
        closes = [100 + 0.7 * i + (2 if i % 3 == 0 else -1 if i % 3 == 1 else 0)
                  for i in range(200)]
        df = indicators.add_indicators(_frame(closes))
        expect = _tema_recursive([float(x) for x in closes], 21)
        # Nested EMAs compound the warmup: TEMA(21) is NaN until
        # bar 60 (each level needs 21 valid inputs: 20+20+20).
        self.assertTrue(df["tema_fast"].iloc[:60].isna().all())
        self.assertAlmostEqual(df["tema_fast"].iloc[60], expect[60], places=6)
        self.assertAlmostEqual(df["tema_fast"].iloc[100], expect[100], places=6)
        self.assertAlmostEqual(df["tema_fast"].iloc[150], expect[150], places=6)

    def test_tema_flat_series(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertAlmostEqual(df["tema_fast"].iloc[400], 100.0)
        self.assertAlmostEqual(df["tema_slow"].iloc[400], 100.0)
        self.assertAlmostEqual(df["tema_trend"].iloc[400], 100.0)

    def test_tema_leads_ema_on_trend(self):
        # TEMA reacts faster than a plain EMA of the same length:
        # on a steady rise TEMA(21) sits above EMA(21).
        df = indicators.add_indicators(_rise_frame())
        from strategies import base as B
        ema21 = B.ema(df["c"], 21)
        self.assertGreater(df["tema_fast"].iloc[-1], ema21.iloc[-1])

    def test_tema_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        # TEMA(n) first valid at bar 3n-3: 60 / 147 / 297.
        self.assertTrue(df["tema_fast"].iloc[:60].isna().all())
        self.assertFalse(np.isnan(df["tema_fast"].iloc[60]))
        self.assertTrue(df["tema_slow"].iloc[:147].isna().all())
        self.assertFalse(np.isnan(df["tema_slow"].iloc[147]))
        self.assertTrue(df["tema_trend"].iloc[:297].isna().all())
        self.assertFalse(np.isnan(df["tema_trend"].iloc[297]))

    def test_long_entry_on_cross_with_trend(self):
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:320].any())
        self.assertTrue(df["long_entry"].any())
        self.assertEqual(int(df["long_entry"].sum()), 1)

    def test_short_entry_on_cross_with_trend(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:320].any())
        self.assertTrue(df["short_entry"].any())
        self.assertEqual(int(df["short_entry"].sum()), 1)

    def test_trend_filter_blocks_countertrend_cross(self):
        rows = pd.DataFrame([
            dict(c=101.0, tema_fast=100.0, tema_slow=100.0, tema_trend=100.0),
            dict(c=102.0, tema_fast=101.0, tema_slow=100.0, tema_trend=100.0),
            dict(c=103.0, tema_fast=102.0, tema_slow=100.0, tema_trend=100.0),
            dict(c=101.0, tema_fast=99.0, tema_slow=100.0, tema_trend=100.0),
            dict(c=99.0, tema_fast=98.0, tema_slow=100.0, tema_trend=100.0),
            dict(c=99.0, tema_fast=101.0, tema_slow=100.0, tema_trend=100.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertFalse(df["short_entry"].iloc[3])
        self.assertFalse(df["long_entry"].iloc[5])
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertTrue(df["short_exit"].iloc[5])

    def test_exit_columns_direct(self):
        rows = pd.DataFrame([
            dict(c=100.0, tema_fast=100.0, tema_slow=100.0, tema_trend=99.0),
            dict(c=100.0, tema_fast=102.0, tema_slow=100.0, tema_trend=99.0),
            dict(c=100.0, tema_fast=101.0, tema_slow=100.0, tema_trend=99.0),
            dict(c=100.0, tema_fast=99.0, tema_slow=100.0, tema_trend=99.0),
            dict(c=100.0, tema_fast=98.0, tema_slow=100.0, tema_trend=101.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["short_exit"].iloc[1])
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertFalse(df["long_exit"].iloc[1])
        self.assertFalse(df["short_exit"].iloc[3])
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertFalse(df["short_entry"].iloc[3])

    def test_no_entry_before_trend_tema(self):
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:297].any())
        self.assertFalse(df["short_entry"].iloc[:297].any())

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
        self.assertEqual(risk.WARMUP, 320)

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

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = _run(_frame(closes))
        df2 = _run(_frame(closes + [300.0] * 50))
        for col in ("tema_fast", "tema_slow", "tema_trend",
                    "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["tema_trend"].isna().all())


if __name__ == "__main__":
    unittest.main()
