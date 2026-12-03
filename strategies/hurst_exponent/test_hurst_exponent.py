"""Hurst exponent regime filter tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.hurst_exponent import indicators, risk, signals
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


def _trend_frame(n=300, seed=11):
    """Noisy uptrend: drift 0.002, vol 0.005. R/S Hurst reads ~0.64."""
    rng = np.random.default_rng(seed)
    rets = rng.normal(0.002, 0.005, n)
    c = 100 * np.exp(np.cumsum(rets))
    return _frame(c)


def _meanrev_frame(n=300, seed=5):
    """AR(1) with -0.7 coefficient: strongly anti-persistent.
    R/S Hurst reads ~0.27."""
    rng = np.random.default_rng(seed)
    x = [0.0]
    for _ in range(n):
        x.append(-0.7 * x[-1] + rng.normal(0, 1))
    return _frame(100 + np.array(x))


class TestHurstExponent(unittest.TestCase):
    def test_registered(self):
        self.assertIn("hurst_exponent", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["hurst_exponent"]
        self.assertEqual(spec.slug, "hurst_exponent")
        self.assertEqual(spec.warmup_bars, 120)
        self.assertIn("Hurst", spec.description)
        self.assertIn("hurstexponent", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_hurst_warmup_nans(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertTrue(df["hurst"].iloc[:100].isna().all())
        self.assertFalse(np.isnan(df["hurst"].iloc[100]))

    def test_hurst_random_walk_in_range(self):
        # R/S Hurst on a random walk is upward-biased at n=100
        # (median ~0.62); assert only finiteness and the [0, 1] range.
        df = indicators.add_indicators(_random_walk_frame())
        h = df["hurst"].dropna()
        self.assertTrue(np.isfinite(h).all())
        self.assertTrue(((h >= 0) & (h <= 1)).all())

    def test_hurst_high_on_trend(self):
        df = indicators.add_indicators(_trend_frame())
        self.assertGreater(df["hurst"].iloc[-1], 0.55)
        self.assertTrue(df["trend_regime"].iloc[-1])
        self.assertFalse(df["mr_regime"].iloc[-1])

    def test_hurst_low_on_mean_reversion(self):
        df = indicators.add_indicators(_meanrev_frame())
        self.assertLess(df["hurst"].iloc[-1], 0.45)
        self.assertTrue(df["mr_regime"].iloc[-1])
        self.assertFalse(df["trend_regime"].iloc[-1])

    def test_hurst_flat_series_nan(self):
        # Constant prices -> zero return variance -> undefined Hurst.
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["hurst"].iloc[100:].isna().all())

    def test_trend_regime_trades_cross(self):
        rows = pd.DataFrame([
            dict(ema_fast=100.0, ema_slow=100.0, trend_regime=True, mr_regime=False),
            dict(ema_fast=101.0, ema_slow=100.0, trend_regime=True, mr_regime=False),
            dict(ema_fast=102.0, ema_slow=100.0, trend_regime=True, mr_regime=False),
            dict(ema_fast=99.0, ema_slow=100.0, trend_regime=True, mr_regime=False),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[1])   # cross up, trend -> long
        self.assertTrue(df["short_entry"].iloc[3])  # cross down, trend -> short
        self.assertFalse(df["short_entry"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[3])

    def test_mr_regime_fades_cross(self):
        rows = pd.DataFrame([
            dict(ema_fast=100.0, ema_slow=100.0, trend_regime=False, mr_regime=True),
            dict(ema_fast=101.0, ema_slow=100.0, trend_regime=False, mr_regime=True),
            dict(ema_fast=102.0, ema_slow=100.0, trend_regime=False, mr_regime=True),
            dict(ema_fast=99.0, ema_slow=100.0, trend_regime=False, mr_regime=True),
        ])
        df = signals.add_signals(rows)
        # Cross up faded -> short; cross down faded -> long.
        self.assertTrue(df["short_entry"].iloc[1])
        self.assertTrue(df["long_entry"].iloc[3])
        self.assertFalse(df["long_entry"].iloc[1])
        self.assertFalse(df["short_entry"].iloc[3])

    def test_dead_zone_blocks_entries(self):
        rows = pd.DataFrame([
            dict(ema_fast=100.0, ema_slow=100.0, trend_regime=False, mr_regime=False),
            dict(ema_fast=101.0, ema_slow=100.0, trend_regime=False, mr_regime=False),
            dict(ema_fast=99.0, ema_slow=100.0, trend_regime=False, mr_regime=False),
        ])
        df = signals.add_signals(rows)
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_exits_are_opposite_cross(self):
        # In trend regime, a long entered on cross up exits on
        # cross down; in MR regime a long entered on cross down
        # exits on cross up.
        rows = pd.DataFrame([
            dict(ema_fast=100.0, ema_slow=100.0, trend_regime=True, mr_regime=False),
            dict(ema_fast=101.0, ema_slow=100.0, trend_regime=True, mr_regime=False),
            dict(ema_fast=99.0, ema_slow=100.0, trend_regime=True, mr_regime=False),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertTrue(df["short_exit"].iloc[1])
        self.assertFalse(df["short_exit"].iloc[2])

    def test_no_entry_before_hurst_warmup(self):
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:100].any())
        self.assertFalse(df["short_entry"].iloc[:100].any())

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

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
        self.assertEqual(risk.WARMUP, 120)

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
        for col in ("hurst", "ema_fast", "ema_slow",
                    "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["hurst"].isna().all())


if __name__ == "__main__":
    unittest.main()
