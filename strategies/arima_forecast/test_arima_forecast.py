"""ARIMA(5,1,0) forecast-direction tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.arima_forecast import indicators, risk, signals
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
    """Flat 100 for 60 bars, then +0.2%/bar (exp) for 1440 bars."""
    closes = [100.0] * 60 + [100.0 * float(np.exp(0.002 * i)) for i in range(1, 1441)]
    return _frame(closes)


def _fall_frame():
    """Flat 100 for 60 bars, then -0.2%/bar (exp) for 1440 bars."""
    closes = [100.0] * 60 + [100.0 * float(np.exp(-0.002 * i)) for i in range(1, 1441)]
    return _frame(closes)


class TestArimaForecast(unittest.TestCase):
    def test_registered(self):
        self.assertIn("arima_forecast", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["arima_forecast"]
        self.assertEqual(spec.slug, "arima_forecast")
        self.assertEqual(spec.warmup_bars, 550)
        self.assertIn("ARIMA", spec.description)
        self.assertIn("tildalice", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_forecast_arithmetic_hand_computed(self):
        # coef [c, phi1..phi5], recent most-recent-first.
        coef = np.array([0.0001, 0.5, 0.3, 0.1, 0.05, 0.05])
        recent = np.array([0.002, 0.001, 0.0, -0.001, 0.003])
        # 0.0001 + 0.5*0.002 + 0.3*0.001 + 0.1*0 + 0.05*(-0.001)
        #        + 0.05*0.003 = 0.0015
        self.assertAlmostEqual(
            indicators.forecast_from_coef(coef, recent), 0.0015, places=9)

    def test_fit_ar_recovers_known_ar1(self):
        rng = np.random.default_rng(11)
        n = 3000
        eps = rng.normal(0, 0.001, n)
        r = np.zeros(n)
        for t in range(1, n):
            r[t] = 0.6 * r[t - 1] + eps[t]
        coef = indicators.fit_ar(r[-500:], order=5)
        self.assertAlmostEqual(coef[1], 0.6, delta=0.15)
        for j in range(2, 6):
            self.assertLess(abs(coef[j]), 0.15)

    def test_fit_ar_constant_returns(self):
        # A constant return series is perfectly predictable: the
        # fitted values equal the constant, so the forecast does too.
        r = np.full(600, 0.001)
        coef = indicators.fit_ar(r, order=5)
        self.assertAlmostEqual(
            indicators.forecast_from_coef(coef, np.full(5, 0.001)),
            0.001, delta=1e-6)

    def test_forecast_nan_before_first_fit(self):
        df = indicators.add_indicators(_random_walk_frame(n=1500))
        self.assertTrue(df["arima_fc"].iloc[:500].isna().all())
        self.assertFalse(np.isnan(df["arima_fc"].iloc[500]))
        # Forecasts are small (return-scale), not price-scale.
        self.assertTrue((df["arima_fc"].iloc[500:].abs() < 0.1).all())

    def test_forecast_uses_only_past_data(self):
        # Appending future bars must not change earlier forecasts.
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = indicators.add_indicators(_frame(closes))
        df2 = indicators.add_indicators(_frame(closes + [300.0] * 50))
        pd.testing.assert_series_equal(
            df1["arima_fc"].iloc[:1300].reset_index(drop=True),
            df2["arima_fc"].iloc[:1300].reset_index(drop=True),
            check_names=False)

    def test_refit_cadence_changes_coefs(self):
        # Two adjacent 24-bar segments straddling a regime change get
        # different forecasts than a single stale fit would give:
        # verify the forecast actually updates at refit boundaries
        # (i.e. it is not a single constant series).
        df = indicators.add_indicators(_random_walk_frame(n=1500))
        fc = df["arima_fc"].iloc[500:]
        self.assertGreater(fc.nunique(), 50)

    def test_long_entry_on_rise(self):
        df = _run(_rise_frame())
        # No forecast exists before the first fit at bar 500.
        self.assertFalse(df["long_entry"].iloc[:500].any())
        self.assertTrue(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        for i in df.index[df["long_entry"]]:
            row = df.loc[i]
            self.assertGreater(row["arima_fc"], 0.0005)
            self.assertGreater(row["c"], row["ema_50"])

    def test_short_entry_on_fall(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:500].any())
        self.assertTrue(df["short_entry"].any())
        self.assertFalse(df["long_entry"].any())
        for i in df.index[df["short_entry"]]:
            row = df.loc[i]
            self.assertLess(row["arima_fc"], -0.0005)
            self.assertLess(row["c"], row["ema_50"])

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_exit_on_forecast_sign_change(self):
        rows = pd.DataFrame([
            dict(arima_fc=0.002, c=105.0, ema_50=104.0),
            dict(arima_fc=-0.001, c=105.0, ema_50=104.0),
            dict(arima_fc=-0.002, c=103.0, ema_50=104.0),
            dict(arima_fc=0.001, c=103.0, ema_50=104.0),
        ])
        df = signals.add_signals(rows)
        # Row 0: long entry (fc > 0.0005, price above EMA50).
        self.assertTrue(df["long_entry"].iloc[0])
        # Row 1: forecast flips negative -> long exit, no short entry
        # (fc -0.001 < -0.0005 but price above EMA50).
        self.assertTrue(df["long_exit"].iloc[1])
        self.assertFalse(df["short_entry"].iloc[1])
        # Row 2: short entry (fc < -0.0005, price below EMA50).
        self.assertTrue(df["short_entry"].iloc[2])
        # Row 3: forecast flips positive -> short exit.
        self.assertTrue(df["short_exit"].iloc[3])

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
        self.assertEqual(risk.WARMUP, 550)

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
        for col in ("arima_fc", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["arima_fc"].isna().all())


if __name__ == "__main__":
    unittest.main()
