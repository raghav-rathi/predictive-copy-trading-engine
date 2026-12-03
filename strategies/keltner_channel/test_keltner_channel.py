"""Keltner Channel breakout tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.keltner_channel import indicators, risk, signals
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
    """Flat 100 for 60 bars, then +2.0 per bar for 40 bars."""
    closes = [100.0] * 60 + [100.0 + 2.0 * i for i in range(1, 41)]
    return _frame(closes)


def _fall_frame():
    """Flat 100 for 60 bars, then -2.0 per bar for 40 bars."""
    closes = [100.0] * 60 + [100.0 - 2.0 * i for i in range(1, 41)]
    return _frame(closes)


def _roundtrip_frame():
    """Flat, sharp rise, then sharp fall back to 100."""
    closes = ([100.0] * 60 + [100.0 + 2.0 * i for i in range(1, 21)]
              + [140.0 - 2.0 * i for i in range(1, 21)] + [100.0] * 20)
    return _frame(closes)


class TestKeltnerChannel(unittest.TestCase):
    def test_registered(self):
        self.assertIn("keltner_channel", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["keltner_channel"]
        self.assertEqual(spec.slug, "keltner_channel")
        self.assertEqual(spec.warmup_bars, 30)
        self.assertIn("Keltner", spec.description)
        self.assertIn("investopedia", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_keltner_flat_values(self):
        # Flat 100, h=101, l=99: TR=2 every bar, ATR(10)=2, EMA(20)=100.
        df = indicators.add_indicators(_flat_frame())
        self.assertAlmostEqual(df["kc_mid"].iloc[100], 100.0)
        self.assertAlmostEqual(df["kc_upper"].iloc[100], 104.0)
        self.assertAlmostEqual(df["kc_lower"].iloc[100], 96.0)

    def test_keltner_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["kc_mid"].iloc[:19].isna().all())
        self.assertFalse(np.isnan(df["kc_mid"].iloc[19]))
        self.assertTrue(df["kc_upper"].iloc[:19].isna().all())
        self.assertTrue(df["atr"].iloc[:13].isna().all())
        self.assertFalse(np.isnan(df["atr"].iloc[13]))

    def test_keltner_band_width(self):
        df = indicators.add_indicators(_flat_frame())
        width = df["kc_upper"].iloc[100] - df["kc_lower"].iloc[100]
        self.assertAlmostEqual(width, 4 * df["atr"].iloc[100])

    def test_long_entry_on_breakout(self):
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:60].any())
        self.assertTrue(df["long_entry"].any())
        first = int(df["long_entry"].idxmax())
        self.assertGreater(df["c"].iloc[first], df["kc_upper"].iloc[first])
        self.assertLessEqual(df["c"].iloc[first - 1],
                             df["kc_upper"].iloc[first - 1])

    def test_long_entry_only_on_cross_bar(self):
        df = _run(_rise_frame())
        self.assertEqual(int(df["long_entry"].sum()), 1)

    def test_short_entry_on_breakdown(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:60].any())
        self.assertTrue(df["short_entry"].any())
        first = int(df["short_entry"].idxmax())
        self.assertLess(df["c"].iloc[first], df["kc_lower"].iloc[first])

    def test_short_entry_only_on_cross_bar(self):
        df = _run(_fall_frame())
        self.assertEqual(int(df["short_entry"].sum()), 1)

    def test_exit_on_return_inside(self):
        df = _run(_roundtrip_frame())
        self.assertTrue(df["long_entry"].any())
        entry_bar = int(df["long_entry"].idxmax())
        self.assertTrue(df["long_exit"].iloc[entry_bar + 1:].any())

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_exit_columns_direct(self):
        rows = pd.DataFrame([
            dict(c=100.0, kc_mid=100.0, kc_upper=104.0, kc_lower=96.0),
            dict(c=105.0, kc_mid=100.0, kc_upper=104.0, kc_lower=96.0),
            dict(c=103.0, kc_mid=100.0, kc_upper=104.0, kc_lower=96.0),
            dict(c=100.0, kc_mid=100.0, kc_upper=104.0, kc_lower=96.0),
            dict(c=95.0, kc_mid=100.0, kc_upper=104.0, kc_lower=96.0),
            dict(c=100.0, kc_mid=100.0, kc_upper=104.0, kc_lower=96.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertTrue(df["short_entry"].iloc[4])
        self.assertTrue(df["short_exit"].iloc[5])
        self.assertFalse(df["short_entry"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[4])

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
        for col in ("kc_mid", "kc_upper", "kc_lower",
                    "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["kc_mid"].isna().all())


if __name__ == "__main__":
    unittest.main()
