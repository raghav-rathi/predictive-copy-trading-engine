"""Detrended Price Oscillator (DPO) tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.detrended_oscillator import indicators, risk, signals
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
    """Flat 100 for 40 bars, then +0.5 per bar for 40 bars."""
    closes = [100.0] * 40 + [100.0 + 0.5 * i for i in range(1, 41)]
    return _frame(closes)


def _fall_frame():
    """Flat 100 for 40 bars, then -0.5 per bar for 40 bars."""
    closes = [100.0] * 40 + [100.0 - 0.5 * i for i in range(1, 41)]
    return _frame(closes)


class TestDetrendedOscillator(unittest.TestCase):
    def test_registered(self):
        self.assertIn("detrended_oscillator", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["detrended_oscillator"]
        self.assertEqual(spec.slug, "detrended_oscillator")
        self.assertEqual(spec.warmup_bars, 40)
        self.assertIn("DPO", spec.description)
        self.assertIn("stockcharts", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_dpo_math_hand_computed(self):
        # Flat 100 for 40 bars, then +0.5/bar. SMA(20) is valid from
        # bar 19; shifted back 11, dpo_sma is valid from bar 30 and
        # equals the mean of closes bars 11..30 = 100. DPO[40] =
        # c[40] - SMA(20)[29] = 100.5 - 100 = 0.5; DPO[39] = 0.
        df = indicators.add_indicators(_rise_frame())
        self.assertAlmostEqual(df["dpo_sma"].iloc[30], 100.0, places=6)
        self.assertAlmostEqual(df["dpo"].iloc[39], 0.0, places=6)
        self.assertAlmostEqual(df["dpo"].iloc[40], 0.5, places=6)
        # Later in the rise the centred SMA lags the rising close,
        # so DPO stays positive and grows.
        self.assertGreater(df["dpo"].iloc[79], df["dpo"].iloc[40])

    def test_dpo_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        # SMA(20) valid from bar 19, shifted back 11 -> DPO valid from 30.
        self.assertTrue(df["dpo_sma"].iloc[:30].isna().all())
        self.assertTrue(df["dpo"].iloc[:30].isna().all())
        self.assertFalse(np.isnan(df["dpo"].iloc[30]))

    def test_dpo_flat_series(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertAlmostEqual(df["dpo_sma"].iloc[100], 100.0)
        self.assertAlmostEqual(df["dpo"].iloc[100], 0.0)

    def test_atr_column(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertIn("atr", df.columns)
        self.assertTrue(df["atr"].iloc[:13].isna().all())
        self.assertFalse(np.isnan(df["atr"].iloc[13]))
        self.assertTrue((df["atr"].iloc[14:] > 0).all())

    def test_long_entry_on_zero_cross(self):
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:40].any())
        self.assertTrue(df["long_entry"].iloc[40])

    def test_long_entry_only_on_cross_bar(self):
        df = _run(_rise_frame())
        # DPO stays above 0 for the whole rise; only the crossing bar enters.
        self.assertEqual(int(df["long_entry"].sum()), 1)

    def test_short_entry_on_zero_cross(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:40].any())
        self.assertTrue(df["short_entry"].iloc[40])

    def test_short_entry_only_on_cross_bar(self):
        df = _run(_fall_frame())
        self.assertEqual(int(df["short_entry"].sum()), 1)

    def test_exit_columns_direct(self):
        rows = pd.DataFrame({"dpo": [-1.0, 0.5, 0.5, -0.5, -0.5, 0.5]})
        df = signals.add_signals(rows)
        # Row 1: cross above 0 -> long entry + short exit.
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertTrue(df["short_exit"].iloc[1])
        # Row 3: cross below 0 -> short entry + long exit.
        self.assertTrue(df["short_entry"].iloc[3])
        self.assertTrue(df["long_exit"].iloc[3])
        # Row 5: cross above 0 again -> long entry + short exit.
        self.assertTrue(df["long_entry"].iloc[5])
        self.assertTrue(df["short_exit"].iloc[5])
        # No entry/exit on non-crossing rows.
        self.assertFalse(df["long_entry"].iloc[2])
        self.assertFalse(df["short_entry"].iloc[4])
        self.assertFalse(df["long_exit"].iloc[1])
        self.assertFalse(df["short_exit"].iloc[3])

    def test_no_entry_before_warmup(self):
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:30].any())
        self.assertFalse(df["short_entry"].iloc[:30].any())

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
        self.assertEqual(risk.WARMUP, 40)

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
        for col in ("dpo_sma", "dpo", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["dpo"].isna().all())


if __name__ == "__main__":
    unittest.main()
