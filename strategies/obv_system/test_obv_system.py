"""On-Balance Volume trend system tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.obv_system import indicators, risk, signals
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
    """Flat 100 for 60 bars, then +0.5 per bar for 40 bars, vol 100."""
    closes = [100.0] * 60 + [100.0 + 0.5 * i for i in range(1, 41)]
    return _frame(closes)


def _fall_frame():
    """Flat 100 for 60 bars, then -0.5 per bar for 40 bars, vol 100."""
    closes = [100.0] * 60 + [100.0 - 0.5 * i for i in range(1, 41)]
    return _frame(closes)


def _roundtrip_frame():
    """Flat, rise, then fall back to flat."""
    closes = ([100.0] * 60 + [100.0 + 0.5 * i for i in range(1, 41)]
              + [120.0 - 0.5 * i for i in range(1, 41)] + [100.0] * 20)
    return _frame(closes)


class TestObvSystem(unittest.TestCase):
    def test_registered(self):
        self.assertIn("obv_system", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["obv_system"]
        self.assertEqual(spec.slug, "obv_system")
        self.assertEqual(spec.warmup_bars, 25)
        self.assertIn("OBV", spec.description)
        self.assertIn("stockcharts", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_obv_hand_computed(self):
        # Closes 100, 101, 102, 102, 101 with vol 100:
        # diffs +1,+1,0,-1 -> OBV 0, 100, 200, 200, 100.
        df = indicators.add_indicators(
            _frame([100.0, 101.0, 102.0, 102.0, 101.0]))
        self.assertEqual(list(df["obv"]), [0.0, 100.0, 200.0, 200.0, 100.0])
        self.assertEqual(list(df["obv_dir"]), [0, 1, 1, 0, -1])

    def test_obv_volume_weighted(self):
        # Same closes, volumes 10 / 20 / 30 / 40 / 50:
        # OBV 0, 20, 50, 50, 0.
        df = indicators.add_indicators(_frame(
            [100.0, 101.0, 102.0, 102.0, 101.0],
            vols=[10.0, 20.0, 30.0, 40.0, 50.0]))
        self.assertEqual(list(df["obv"]), [0.0, 20.0, 50.0, 50.0, 0.0])

    def test_obv_flat_series(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue((df["obv"] == 0).all())
        self.assertTrue((df["obv_dir"] == 0).all())

    def test_sma_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["sma20"].iloc[:19].isna().all())
        self.assertFalse(np.isnan(df["sma20"].iloc[19]))
        self.assertAlmostEqual(df["sma20"].iloc[100], 100.0)

    def test_long_entry_on_obv_flip_up(self):
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:60].any())
        self.assertTrue(df["long_entry"].iloc[60])
        self.assertEqual(int(df["long_entry"].sum()), 1)

    def test_short_entry_on_obv_flip_down(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:60].any())
        self.assertTrue(df["short_entry"].iloc[60])
        self.assertEqual(int(df["short_entry"].sum()), 1)

    def test_sma_filter_blocks_countertrend_flip(self):
        # OBV flips up while the close is BELOW SMA(20): no long.
        rows = pd.DataFrame([
            dict(c=100.0, sma20=100.0, obv_dir=0),
            dict(c=99.0, sma20=100.0, obv_dir=1),
            dict(c=101.0, sma20=100.0, obv_dir=-1),
        ])
        df = signals.add_signals(rows)
        self.assertFalse(df["long_entry"].iloc[1])
        self.assertFalse(df["short_entry"].iloc[2])

    def test_exit_on_obv_flip(self):
        df = _run(_roundtrip_frame())
        self.assertTrue(df["long_entry"].any())
        entry_bar = int(df["long_entry"].idxmax())
        self.assertTrue(df["long_exit"].iloc[entry_bar + 1:].any())

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["long_exit"].any())
        self.assertFalse(df["short_exit"].any())

    def test_exit_columns_direct(self):
        rows = pd.DataFrame([
            dict(c=100.0, sma20=100.0, obv_dir=0),
            dict(c=101.0, sma20=100.0, obv_dir=1),
            dict(c=101.0, sma20=100.0, obv_dir=1),
            dict(c=99.0, sma20=100.0, obv_dir=-1),
            dict(c=99.0, sma20=100.0, obv_dir=-1),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[2])
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertTrue(df["short_entry"].iloc[3])
        self.assertTrue(df["short_exit"].iloc[1])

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
        self.assertEqual(risk.WARMUP, 25)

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
        for col in ("obv", "sma20", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["sma20"].isna().all())


if __name__ == "__main__":
    unittest.main()
