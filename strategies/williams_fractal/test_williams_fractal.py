"""Williams Fractal breakout tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.williams_fractal import indicators, risk, signals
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


def _peak_frame():
    """Flat 100, then a 5-bar peak centered at bar 12 (high 106),
    confirmed at bar 14; closes then break above 106 at bar 16."""
    closes = [100.0] * 10 + [100.5, 101.0, 102.0, 101.5, 101.0,
                             104.0, 107.0, 108.0]
    highs = [101.0] * 10 + [102.0, 104.0, 106.0, 103.0, 102.0,
                            105.0, 108.0, 109.0]
    lows = [99.0] * 10 + [99.5, 100.0, 101.0, 100.5, 100.0,
                          103.0, 106.0, 107.0]
    return _frame(closes, highs=highs, lows=lows)


def _trough_frame():
    """Flat 100, then a 5-bar trough centered at bar 12 (low 94),
    confirmed at bar 14; closes then break below 94 at bar 16."""
    closes = [100.0] * 10 + [99.5, 99.0, 98.0, 98.5, 99.0,
                             96.0, 93.0, 92.0]
    highs = [101.0] * 10 + [100.0, 99.5, 98.5, 99.0, 99.5,
                            96.5, 93.5, 92.5]
    lows = [99.0] * 10 + [98.0, 96.0, 94.0, 97.0, 98.0,
                          95.0, 92.0, 91.0]
    return _frame(closes, highs=highs, lows=lows)


def _two_peak_frame():
    """_peak_frame extended with a second, higher peak centered at
    bar 20 (high 115), confirmed at bar 22."""
    closes = [100.0] * 10 + [100.5, 101.0, 102.0, 101.5, 101.0,
                             104.0, 107.0, 108.0,
                             109.0, 110.0, 111.0, 110.0, 109.0]
    highs = [101.0] * 10 + [102.0, 104.0, 106.0, 103.0, 102.0,
                            105.0, 108.0, 109.0,
                            110.0, 112.0, 115.0, 111.0, 110.0]
    lows = [99.0] * 10 + [99.5, 100.0, 101.0, 100.5, 100.0,
                          103.0, 106.0, 107.0,
                          108.0, 109.0, 110.0, 109.0, 108.0]
    return _frame(closes, highs=highs, lows=lows)


class TestWilliamsFractal(unittest.TestCase):
    def test_registered(self):
        self.assertIn("williams_fractal", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["williams_fractal"]
        self.assertEqual(spec.slug, "williams_fractal")
        self.assertEqual(spec.warmup_bars, 20)
        self.assertIn("fractal", spec.description.lower())
        self.assertIn("investopedia.com/terms/f/fractal", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_up_fractal_detection_exact(self):
        df = indicators.add_indicators(_peak_frame())
        # Center bar 12 (high 106) beats its four neighbours
        # (102, 104, 103, 102); the level appears at bar 14.
        self.assertTrue(df["up_fractal"].iloc[:14].isna().all())
        self.assertAlmostEqual(df["up_fractal"].iloc[14], 106.0)
        # No other up fractal in this frame.
        self.assertEqual(int(df["up_fractal"].notna().sum()), 1)

    def test_down_fractal_detection_exact(self):
        df = indicators.add_indicators(_trough_frame())
        self.assertTrue(df["down_fractal"].iloc[:14].isna().all())
        self.assertAlmostEqual(df["down_fractal"].iloc[14], 94.0)
        self.assertEqual(int(df["down_fractal"].notna().sum()), 1)

    def test_fractal_not_visible_before_confirmation(self):
        df = indicators.add_indicators(_peak_frame())
        # The peak is fully formed at bar 12, but the level must
        # not exist before the two right-hand bars close (bar 14).
        self.assertTrue(df["last_up_frac"].iloc[:14].isna().all())
        self.assertAlmostEqual(df["last_up_frac"].iloc[14], 106.0)

    def test_last_frac_ffill_second_fractal(self):
        df = indicators.add_indicators(_two_peak_frame())
        self.assertAlmostEqual(df["last_up_frac"].iloc[14], 106.0)
        self.assertAlmostEqual(df["last_up_frac"].iloc[21], 106.0)
        self.assertAlmostEqual(df["last_up_frac"].iloc[22], 115.0)
        self.assertEqual(int(df["up_fractal"].notna().sum()), 2)

    def test_long_entry_on_break(self):
        df = _run(_peak_frame())
        self.assertFalse(df["long_entry"].iloc[:16].any())
        self.assertTrue(df["long_entry"].iloc[16])
        self.assertEqual(int(df["long_entry"].sum()), 1)

    def test_short_entry_on_break(self):
        df = _run(_trough_frame())
        self.assertFalse(df["short_entry"].iloc[:16].any())
        self.assertTrue(df["short_entry"].iloc[16])
        self.assertEqual(int(df["short_entry"].sum()), 1)

    def test_exit_columns_direct(self):
        rows = pd.DataFrame([
            dict(c=100.0, last_up_frac=106.0, last_down_frac=94.0),
            dict(c=107.0, last_up_frac=106.0, last_down_frac=94.0),
            dict(c=105.0, last_up_frac=106.0, last_down_frac=94.0),
            dict(c=93.0, last_up_frac=106.0, last_down_frac=94.0),
            dict(c=95.0, last_up_frac=106.0, last_down_frac=94.0),
        ])
        df = signals.add_signals(rows)
        # Row 1: cross above 106 -> long entry + short exit.
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertTrue(df["short_exit"].iloc[1])
        # Row 3: cross below 94 -> short entry + long exit.
        self.assertTrue(df["short_entry"].iloc[3])
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertFalse(df["long_entry"].iloc[3])
        self.assertFalse(df["short_entry"].iloc[1])

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["long_exit"].any())
        self.assertFalse(df["short_exit"].any())
        self.assertTrue(df["last_up_frac"].isna().all())
        self.assertTrue(df["last_down_frac"].isna().all())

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
        for col in ("up_fractal", "down_fractal", "last_up_frac",
                    "last_down_frac", "long_entry", "short_entry",
                    "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["last_up_frac"].isna().all())


if __name__ == "__main__":
    unittest.main()
