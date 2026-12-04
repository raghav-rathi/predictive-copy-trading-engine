"""Williams Accumulation/Distribution tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.williams_accumulation_distribution import indicators, risk, signals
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
    """Flat 100 for 60 bars, then +0.5 per bar for 80 bars."""
    closes = [100.0] * 60 + [100.0 + 0.5 * i for i in range(1, 81)]
    return _frame(closes)


def _fall_frame():
    """Flat 100 for 60 bars, then -0.5 per bar for 80 bars."""
    closes = [100.0] * 60 + [100.0 - 0.5 * i for i in range(1, 81)]
    return _frame(closes)


class TestWilliamsAccumulationDistribution(unittest.TestCase):
    def test_registered(self):
        self.assertIn("williams_accumulation_distribution", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["williams_accumulation_distribution"]
        self.assertEqual(spec.slug, "williams_accumulation_distribution")
        self.assertEqual(spec.warmup_bars, 30)
        self.assertIn("Williams", spec.description)
        self.assertIn("ta-lib", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_wad_math_hand_computed(self):
        # Hand-computed per the TA-Lib definition:
        # bar1: c 102 > prev 100 -> + (102 - min(100, 101)) = +2
        # bar2: c 101 < prev 102 -> + (101 - max(102, 103)) = -2
        # bar3: c 103 > prev 101 -> + (103 - min(101, 102)) = +2
        # bar4: c 100 < prev 103 -> + (100 - max(103, 101)) = -3
        closes = [100, 102, 101, 103, 100]
        highs = [101, 103, 103, 104, 101]
        lows = [99, 101, 100, 102, 99]
        df = indicators.add_indicators(_frame(closes, highs=highs, lows=lows))
        self.assertListEqual(list(df["wad_inc"]), [0.0, 2.0, -2.0, 2.0, -3.0])
        self.assertListEqual(list(df["wad"]), [0.0, 2.0, 0.0, 2.0, -1.0])
        self.assertListEqual(list(df["trh"].iloc[1:]), [103.0, 103.0, 104.0, 103.0])
        self.assertListEqual(list(df["trl"].iloc[1:]), [100.0, 100.0, 101.0, 99.0])

    def test_wad_flat_bar_adds_zero(self):
        # A bar closing exactly at the prior close adds 0 even when
        # its high/low extend beyond the prior close.
        closes = [100, 100, 100]
        highs = [105, 105, 105]
        lows = [95, 95, 95]
        df = indicators.add_indicators(_frame(closes, highs=highs, lows=lows))
        self.assertListEqual(list(df["wad_inc"]), [0.0, 0.0, 0.0])
        self.assertListEqual(list(df["wad"]), [0.0, 0.0, 0.0])

    def test_wad_oscillator_warmup(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["wad_sma"].iloc[:12].isna().all())
        self.assertFalse(np.isnan(df["wad_sma"].iloc[12]))
        self.assertTrue(df["wad_osc"].iloc[:12].isna().all())
        self.assertFalse(np.isnan(df["wad_osc"].iloc[12]))
        # Flat series: WAD is 0, oscillator is 0.
        self.assertAlmostEqual(df["wad"].iloc[100], 0.0)
        self.assertAlmostEqual(df["wad_osc"].iloc[100], 0.0)

    def test_oscillator_sign_on_trend(self):
        df = indicators.add_indicators(_rise_frame())
        # In a steady rise WAD runs ahead of its 13-bar average.
        self.assertGreater(df["wad_osc"].iloc[-1], 0)
        df2 = indicators.add_indicators(_fall_frame())
        self.assertLess(df2["wad_osc"].iloc[-1], 0)

    def test_long_entry_on_rise(self):
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:60].any())
        self.assertTrue(df["long_entry"].any())
        # First long entry is the first rise bar: oscillator crosses
        # above 0 with price above EMA(20).
        self.assertTrue(df["long_entry"].iloc[60])
        for i in df.index[df["long_entry"]]:
            row = df.loc[i]
            self.assertGreater(row["wad_osc"], 0)
            self.assertGreater(row["c"], row["ema_20"])

    def test_short_entry_on_fall(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:60].any())
        self.assertTrue(df["short_entry"].any())
        self.assertTrue(df["short_entry"].iloc[60])
        for i in df.index[df["short_entry"]]:
            row = df.loc[i]
            self.assertLess(row["wad_osc"], 0)
            self.assertLess(row["c"], row["ema_20"])

    def test_entry_needs_ema_filter(self):
        # Oscillator crosses above 0 but price is BELOW EMA(20):
        # no long entry, and no short exit confusion either.
        rows = pd.DataFrame([
            dict(wad_osc=-1.0, c=99.0, ema_20=100.0),
            dict(wad_osc=1.0, c=99.0, ema_20=100.0),
        ])
        df = signals.add_signals(rows)
        self.assertFalse(df["long_entry"].iloc[1])
        self.assertTrue(df["short_exit"].iloc[1])

    def test_exit_columns_direct(self):
        # Oscillator crosses below 0 on row 1 -> long exit.
        # Crosses above 0 on row 3 -> short exit.
        rows = pd.DataFrame([
            dict(wad_osc=1.0, c=105.0, ema_20=100.0),
            dict(wad_osc=-1.0, c=104.0, ema_20=100.0),
            dict(wad_osc=-2.0, c=103.0, ema_20=100.0),
            dict(wad_osc=1.0, c=102.0, ema_20=100.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_exit"].iloc[1])
        self.assertFalse(df["long_exit"].iloc[2])
        self.assertFalse(df["long_exit"].iloc[3])
        self.assertTrue(df["short_exit"].iloc[3])
        self.assertFalse(df["short_exit"].iloc[1])

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

    def test_no_entry_before_warmup(self):
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:20].any())
        self.assertFalse(df["short_entry"].iloc[:20].any())

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["long_exit"].any())
        self.assertFalse(df["short_exit"].any())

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
        for col in ("wad", "wad_osc", "ema_20", "long_entry",
                    "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["wad_sma"].isna().all())


if __name__ == "__main__":
    unittest.main()
