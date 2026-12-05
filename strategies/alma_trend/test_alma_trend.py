"""Arnaud Legoux Moving Average trend tests. Network-free, synthetic data only."""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.alma_trend import indicators, risk, signals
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


def _alma_loop(close, n=9, offset=0.85, sigma=6.0):
    """Independent slow ALMA with explicit loops."""
    m = int(offset * (n - 1))
    s = n / sigma
    w = [math.exp(-((i - m) ** 2) / (2 * s * s)) for i in range(n)]
    wsum = sum(w)
    out = [float("nan")] * len(close)
    for t in range(n - 1, len(close)):
        window = close[t - n + 1 : t + 1]
        out[t] = sum(w[i] * window[i] for i in range(n)) / wsum
    return out


class TestAlmaTrend(unittest.TestCase):
    def test_registered(self):
        self.assertIn("alma_trend", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["alma_trend"]
        self.assertEqual(spec.slug, "alma_trend")
        self.assertEqual(spec.warmup_bars, 60)
        self.assertIn("Legoux", spec.description)
        self.assertIn("ta-lib.org", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_weights_hand_computed(self):
        # m = floor(0.85*8) = 6, s = 9/6 = 1.5; peak weight at i=6 is 1.0.
        w = indicators.alma_weights()
        self.assertEqual(len(w), 9)
        self.assertAlmostEqual(w[6], 1.0, places=12)
        self.assertEqual(int(np.argmax(w)), 6)
        self.assertAlmostEqual(w[0], math.exp(-(6 ** 2) / (2 * 1.5 ** 2)), places=12)
        self.assertAlmostEqual(w[8], math.exp(-(2 ** 2) / (2 * 1.5 ** 2)), places=12)
        # Weights are symmetric around m=6 only where the window allows;
        # w[5] == w[7] (both 1 away from m).
        self.assertAlmostEqual(w[5], w[7], places=12)

    def test_alma_hand_computed_small_window(self):
        # Closes 1..9: ALMA = sum(w[i]*(i+1)) / sum(w), hand-computed.
        closes = np.arange(1, 10, dtype=float)
        got = indicators.alma(closes)
        w = indicators.alma_weights()
        expect = sum(w[i] * (i + 1) for i in range(9)) / w.sum()
        self.assertAlmostEqual(got[8], expect, places=12)

    def test_alma_matches_independent_loop(self):
        rng = np.random.default_rng(11)
        closes = 100 * np.exp(np.cumsum(rng.normal(0.001, 0.01, 400)))
        df = indicators.add_indicators(_frame(closes))
        expect = _alma_loop(closes.tolist())
        for i in range(8, 400):
            self.assertAlmostEqual(df["alma"].iloc[i], expect[i], places=9)

    def test_alma_first_valid_bar(self):
        df = indicators.add_indicators(_random_walk_frame(n=300))
        self.assertTrue(df["alma"].iloc[:8].isna().all())
        self.assertFalse(np.isnan(df["alma"].iloc[8]))

    def test_alma_constant_series(self):
        df = indicators.add_indicators(_frame([100.0] * 300))
        self.assertTrue((df["alma"].iloc[8:] == 100.0).all())

    def test_alma_tracks_ramp_closely(self):
        # On a steady ramp ALMA(9) sits within ~2.5 of price (Gaussian
        # window centred near the newest bars); SMA(9) lags ~4.
        closes = 100 + np.arange(300, dtype=float)
        df = indicators.add_indicators(_frame(closes))
        lag = (closes - df["alma"]).iloc[100:]
        self.assertLess(lag.mean(), 2.5)
        self.assertGreater(lag.mean(), 0.0)

    def test_long_entry_on_rising_trend(self):
        closes = 100 + np.arange(300, dtype=float) * 0.5
        df = _run(_frame(closes))
        self.assertTrue(df["long_entry"].any())
        for i in df.index[df["long_entry"]]:
            row = df.loc[i]
            self.assertGreater(row["c"], row["alma"])
            self.assertGreater(row["alma"], df["alma"].iloc[i - 1])
        self.assertFalse(df["short_entry"].any())

    def test_short_entry_on_falling_trend(self):
        closes = 200 - np.arange(300, dtype=float) * 0.5
        df = _run(_frame(closes))
        self.assertTrue(df["short_entry"].any())
        for i in df.index[df["short_entry"]]:
            row = df.loc[i]
            self.assertLess(row["c"], row["alma"])
            self.assertLess(row["alma"], df["alma"].iloc[i - 1])
        self.assertFalse(df["long_entry"].any())

    def test_long_entry_edge_based(self):
        closes = 100 + np.arange(300, dtype=float) * 0.5
        df = _run(_frame(closes))
        le = df["long_entry"].to_numpy()
        self.assertFalse((le[1:] & le[:-1]).any())

    def test_signals_direct(self):
        rows = pd.DataFrame([
            dict(alma=100.0, c=105.0),
            dict(alma=101.0, c=106.0),
            dict(alma=102.0, c=107.0),
            dict(alma=101.5, c=106.0),
            dict(alma=100.0, c=95.0),
            dict(alma=100.0, c=94.0),
        ])
        df = signals.add_signals(rows)
        self.assertFalse(df["long_entry"].iloc[0])
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[2])
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertTrue(df["short_entry"].iloc[4])
        self.assertTrue(df["short_exit"].iloc[5])
        self.assertFalse(df["long_entry"].iloc[4])

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

    def test_no_entry_before_indicators_valid(self):
        # Signal columns may fire as soon as the ALMA is valid (bar 8);
        # the harness enforces WARMUP at execution (see the smoke test
        # below). What must never happen is an entry on a NaN ALMA.
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:8].any())
        self.assertFalse(df["short_entry"].iloc[:8].any())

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
        # The harness must not execute any trade before WARMUP bars.
        if len(res.trades):
            entry_idx = (res.trades["entry_t"] - 1_700_000_000_000) // 3_600_000
            self.assertTrue((entry_idx >= risk.WARMUP).all())

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = _run(_frame(closes))
        df2 = _run(_frame(closes + [300.0] * 50))
        for col in ("alma", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_frame([100.0] * 5))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["alma"].isna().all())


if __name__ == "__main__":
    unittest.main()
