"""Kalman filter trend following tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.kalman_filter_trend import indicators, risk, signals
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
    """Flat 100 for 30 bars, then +0.5 per bar for 40 bars."""
    closes = [100.0] * 30 + [100.0 + 0.5 * i for i in range(1, 41)]
    return _frame(closes)


def _fall_frame():
    """Flat 100 for 30 bars, then -0.5 per bar for 40 bars."""
    closes = [100.0] * 30 + [100.0 - 0.5 * i for i in range(1, 41)]
    return _frame(closes)


def _kalman_recursive(closes, q=0.01, r=1.0, p0=1.0):
    """Hand-rolled 1-D Kalman recursion, written from the spec."""
    x = closes[0]
    p = p0
    out = []
    for z in closes:
        p_pred = p + q
        k = p_pred / (p_pred + r)
        x = x + k * (z - x)
        p = (1.0 - k) * p_pred
        out.append(x)
    return out


class TestKalmanFilterTrend(unittest.TestCase):
    def test_registered(self):
        self.assertIn("kalman_filter_trend", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["kalman_filter_trend"]
        self.assertEqual(spec.slug, "kalman_filter_trend")
        self.assertEqual(spec.warmup_bars, 30)
        self.assertIn("Kalman", spec.description)
        self.assertIn("quantstart.com", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_kalman_math_hand_computed(self):
        closes = [100.0, 102.0, 101.0, 103.0, 105.0, 104.0, 106.0,
                  108.0, 107.0, 109.0, 111.0, 110.0]
        df = indicators.add_indicators(_frame(closes))
        expect = _kalman_recursive(closes)
        for i, e in enumerate(expect):
            self.assertAlmostEqual(df["kalman"].iloc[i], e, places=9)

    def test_kalman_flat_series(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue((df["kalman"] - 100.0).abs().max() < 1e-9)
        self.assertTrue((df["kalman_sma"].iloc[19:] - 100.0).abs().max() < 1e-9)

    def test_kalman_sma_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["kalman_sma"].iloc[:19].isna().all())
        self.assertFalse(np.isnan(df["kalman_sma"].iloc[19]))

    def test_kalman_lags_price_on_rise(self):
        df = indicators.add_indicators(_rise_frame())
        # Filter trails the rising close and sits above its own SMA.
        self.assertLess(df["kalman"].iloc[-1], df["c"].iloc[-1])
        self.assertGreater(df["kalman"].iloc[-1], df["kalman_sma"].iloc[-1])

    def test_kalman_step_response_partial(self):
        # Flat 100, then a single jump to 110: with steady-state
        # gain K ~ 0.09 the filter moves only ~9% of the way.
        closes = [100.0] * 30 + [110.0]
        df = indicators.add_indicators(_frame(closes))
        self.assertGreater(df["kalman"].iloc[-1], 100.5)
        self.assertLess(df["kalman"].iloc[-1], 101.5)

    def test_long_entry_on_rise(self):
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:30].any())
        self.assertGreaterEqual(int(df["long_entry"].sum()), 1)
        # Every long entry has price above the filter.
        idx = df["long_entry"]
        self.assertTrue((df.loc[idx, "c"] > df.loc[idx, "kalman"]).all())

    def test_short_entry_on_fall(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:30].any())
        self.assertGreaterEqual(int(df["short_entry"].sum()), 1)
        idx = df["short_entry"]
        self.assertTrue((df.loc[idx, "c"] < df.loc[idx, "kalman"]).all())

    def test_entry_requires_price_confirmation_direct(self):
        rows = pd.DataFrame([
            dict(c=100.0, kalman=100.0, kalman_sma=100.0),
            dict(c=99.0, kalman=101.0, kalman_sma=100.0),   # cross up, price BELOW filter
            dict(c=102.0, kalman=102.0, kalman_sma=100.0),
            dict(c=103.0, kalman=99.0, kalman_sma=100.0),   # cross down, price ABOVE filter
        ])
        df = signals.add_signals(rows)
        # Row 1: filter crosses above its SMA but close < filter -> no long.
        self.assertFalse(df["long_entry"].iloc[1])
        # Row 3: filter crosses below its SMA but close > filter -> no short.
        self.assertFalse(df["short_entry"].iloc[3])

    def test_exit_columns_direct(self):
        rows = pd.DataFrame([
            dict(c=102.0, kalman=100.0, kalman_sma=100.0),
            dict(c=99.0, kalman=100.0, kalman_sma=100.0),   # close crosses below filter
            dict(c=101.0, kalman=100.0, kalman_sma=100.0),  # close crosses above filter
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_exit"].iloc[1])
        self.assertTrue(df["short_exit"].iloc[2])
        self.assertFalse(df["short_exit"].iloc[1])
        self.assertFalse(df["long_exit"].iloc[2])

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

    def test_atr_column(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertIn("atr", df.columns)
        self.assertTrue(df["atr"].iloc[:13].isna().all())
        self.assertFalse(np.isnan(df["atr"].iloc[13]))
        self.assertTrue((df["atr"].iloc[14:] > 0).all())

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

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = _run(_frame(closes))
        df2 = _run(_frame(closes + [300.0] * 50))
        for col in ("kalman", "kalman_sma",
                    "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["kalman_sma"].isna().all())


if __name__ == "__main__":
    unittest.main()
