"""Relative Vigor Index tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.relative_vigor import indicators, risk, signals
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


def _bullish_turn_frame():
    """20 bars with (c-o) = -1, (h-l) = 3 (RVI = -1/3), then
    (c-o) rises: -0.5, -0.3, 0, +0.3, ... RVI crosses above
    its signal at bar 20 while still negative."""
    n1, n2 = 20, 10
    opens = [100.0] * (n1 + n2)
    # Bar 19 is deepened to (c-o) = -1.2 so the pre-cross bar sits
    # strictly below its signal (avoids a float-equality edge).
    closes = [99.0] * 19 + [98.8] + [99.5, 99.7, 100.0, 100.3, 100.5,
                            100.7, 101.0, 101.3, 101.5, 101.7]
    highs = [101.0] * (n1 + n2)
    lows = [98.0] * (n1 + n2)
    return _frame(closes, highs=highs, lows=lows, opens=opens)


def _bearish_turn_frame():
    """Mirror: 20 bars with (c-o) = +1, (h-l) = 3 (RVI = +1/3),
    then (c-o) falls. RVI crosses below its signal at bar 20
    while still positive."""
    n1, n2 = 20, 10
    opens = [100.0] * (n1 + n2)
    # Bar 19 is deepened to (c-o) = +1.2 so the pre-cross bar sits
    # strictly above its signal (avoids a float-equality edge).
    closes = [101.0] * 19 + [101.2] + [100.5, 100.3, 100.0, 99.7, 99.5,
                             99.3, 99.0, 98.7, 98.5, 98.3]
    highs = [102.0] * (n1 + n2)
    lows = [99.0] * (n1 + n2)
    return _frame(closes, highs=highs, lows=lows, opens=opens)


class TestRelativeVigor(unittest.TestCase):
    def test_registered(self):
        self.assertIn("relative_vigor", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["relative_vigor"]
        self.assertEqual(spec.slug, "relative_vigor")
        self.assertEqual(spec.warmup_bars, 20)
        self.assertIn("Vigor", spec.description)
        self.assertIn("stockcharts.com", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_rvi_math_constant(self):
        # (c-o) = 2, (h-l) = 4 on every bar -> RVI = 0.5, and the
        # signal converges to 0.5 once four RVI values exist.
        n = 30
        df = indicators.add_indicators(_frame(
            [102.0] * n, highs=[104.0] * n, lows=[100.0] * n,
            opens=[100.0] * n))
        self.assertTrue(df["rvi"].iloc[:9].isna().all())
        self.assertAlmostEqual(df["rvi"].iloc[9], 0.5)
        self.assertAlmostEqual(df["rvi"].iloc[20], 0.5)
        self.assertTrue(df["rvi_signal"].iloc[:12].isna().all())
        self.assertAlmostEqual(df["rvi_signal"].iloc[12], 0.5)
        self.assertAlmostEqual(df["rvi_signal"].iloc[20], 0.5)

    def test_rvi_warmup_nans(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertTrue(df["rvi"].iloc[:9].isna().all())
        self.assertFalse(np.isnan(df["rvi"].iloc[9]))
        self.assertTrue(df["rvi_signal"].iloc[:12].isna().all())
        self.assertFalse(np.isnan(df["rvi_signal"].iloc[12]))

    def test_rvi_signal_wma_math(self):
        # Hand-check the 4-bar WMA: RVI values 0.1, 0.2, 0.3, 0.4
        # give (1*0.1 + 2*0.2 + 3*0.3 + 4*0.4) / 10 = 0.30.
        rows = pd.DataFrame([
            dict(rvi=0.1, rvi_signal=np.nan),
            dict(rvi=0.2, rvi_signal=np.nan),
            dict(rvi=0.3, rvi_signal=np.nan),
            dict(rvi=0.4, rvi_signal=0.30),
        ])
        # Recompute the WMA directly from the indicator helper.
        from strategies.relative_vigor.indicators import _wma
        self.assertAlmostEqual(
            _wma(np.array([0.1, 0.2, 0.3, 0.4])), 0.30, places=9)
        self.assertTrue(np.isnan(_wma(np.array([0.1, np.nan, 0.3, 0.4]))))

    def test_rvi_zero_range_nan(self):
        # Every bar has h == l and c == o: denominator is zero,
        # RVI is NaN, and no signal can fire.
        n = 30
        df = _run(_frame([100.0] * n, highs=[100.0] * n,
                         lows=[100.0] * n, opens=[100.0] * n))
        self.assertTrue(df["rvi"].iloc[9:].isna().all())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_long_entry_on_bullish_cross_negative_rvi(self):
        df = _run(_bullish_turn_frame())
        self.assertFalse(df["long_entry"].iloc[:20].any())
        self.assertTrue(df["long_entry"].iloc[20])
        self.assertLess(df["rvi"].iloc[20], 0)

    def test_short_entry_on_bearish_cross_positive_rvi(self):
        df = _run(_bearish_turn_frame())
        self.assertFalse(df["short_entry"].iloc[:20].any())
        self.assertTrue(df["short_entry"].iloc[20])
        self.assertGreater(df["rvi"].iloc[20], 0)

    def test_level_filter_blocks_late_cross_direct(self):
        rows = pd.DataFrame([
            dict(rvi=-0.2, rvi_signal=-0.1),
            dict(rvi=0.3, rvi_signal=0.2),    # cross up, but RVI > 0
            dict(rvi=0.4, rvi_signal=0.2),
            dict(rvi=-0.3, rvi_signal=-0.2),  # cross down, but RVI < 0
        ])
        df = signals.add_signals(rows)
        # Row 1: cross up while RVI positive -> NO long entry.
        self.assertFalse(df["long_entry"].iloc[1])
        # Row 3: cross down while RVI negative -> NO short entry.
        self.assertFalse(df["short_entry"].iloc[3])
        # Exits are unfiltered: row 1 IS a short exit, row 3 a long exit.
        self.assertTrue(df["short_exit"].iloc[1])
        self.assertTrue(df["long_exit"].iloc[3])

    def test_exit_columns_direct(self):
        rows = pd.DataFrame([
            dict(rvi=0.1, rvi_signal=0.2),
            dict(rvi=0.3, rvi_signal=0.2),   # cross up -> short exit
            dict(rvi=0.1, rvi_signal=0.2),   # cross down -> long exit
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["short_exit"].iloc[1])
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertFalse(df["long_exit"].iloc[1])
        self.assertFalse(df["short_exit"].iloc[2])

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
        self.assertEqual(risk.WARMUP, 20)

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
        for col in ("rvi", "rvi_signal",
                    "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["rvi_signal"].isna().all())


if __name__ == "__main__":
    unittest.main()
