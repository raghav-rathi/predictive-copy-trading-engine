"""Rolling VWAP bands tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.vwap_bands import indicators, risk, signals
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
    """Flat 100 for 60 bars, then +0.5 per bar for 60 bars."""
    closes = [100.0] * 60 + [100.0 + 0.5 * i for i in range(1, 61)]
    return _frame(closes)


def _fall_frame():
    """Flat 100 for 60 bars, then -0.5 per bar for 60 bars."""
    closes = [100.0] * 60 + [100.0 - 0.5 * i for i in range(1, 61)]
    return _frame(closes)


class TestVwapBands(unittest.TestCase):
    def test_registered(self):
        self.assertIn("vwap_bands", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["vwap_bands"]
        self.assertEqual(spec.slug, "vwap_bands")
        self.assertEqual(spec.warmup_bars, 60)
        self.assertIn("VWAP", spec.description)
        self.assertIn("stockcharts", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_vwap_math_hand_computed(self):
        # Flat 100, constant volume: tp = 100 every bar, so the
        # 24-bar rolling VWAP is exactly 100 once it exists.
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["vwap"].iloc[:23].isna().all())
        self.assertAlmostEqual(df["vwap"].iloc[23], 100.0, places=6)
        self.assertAlmostEqual(df["vwap"].iloc[100], 100.0, places=6)
        self.assertAlmostEqual(df["vwap_dev"].iloc[100], 0.0, places=6)
        self.assertAlmostEqual(df["vwap_dev_sd"].iloc[100], 0.0, places=6)
        self.assertAlmostEqual(df["vwap_upper"].iloc[100], 100.0, places=6)
        self.assertAlmostEqual(df["vwap_lower"].iloc[100], 100.0, places=6)

    def test_vwap_bands_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        # VWAP valid from bar 23; the deviation std needs 24 valid
        # deviations, so the bands are valid from bar 46.
        self.assertTrue(df["vwap_upper"].iloc[:46].isna().all())
        self.assertTrue(df["vwap_lower"].iloc[:46].isna().all())
        self.assertFalse(np.isnan(df["vwap_upper"].iloc[46]))

    def test_vwap_volume_weighted(self):
        # Two-bar window: bar 0 tp=100 v=100, bar 1 tp=110 v=300.
        # VWAP = (100*100 + 110*300) / 400 = 107.5, not the plain
        # mean 105 — volume weighting must show.
        df = _frame([100.0, 110.0], highs=[100.5, 110.5],
                    lows=[99.5, 109.5], vols=[100.0, 300.0])
        out = indicators.add_indicators(df, window=2, k=1.5)
        self.assertAlmostEqual(out["vwap"].iloc[1], 107.5, places=6)

    def test_bands_widen_with_volatility(self):
        # A choppy frame has a wider band than a flat frame at the
        # same bar index (deviation std > 0 vs exactly 0).
        rng = np.random.default_rng(11)
        closes = 100 + np.cumsum(rng.normal(0, 1.0, 200))
        df_chop = indicators.add_indicators(_frame(closes))
        df_flat = indicators.add_indicators(_flat_frame(n=200))
        self.assertGreater(df_chop["vwap_dev_sd"].iloc[100],
                           df_flat["vwap_dev_sd"].iloc[100])
        self.assertGreater(df_chop["vwap_upper"].iloc[100],
                           df_chop["vwap_lower"].iloc[100])

    def test_atr_column(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertIn("atr", df.columns)
        self.assertTrue(df["atr"].iloc[:13].isna().all())
        self.assertFalse(np.isnan(df["atr"].iloc[13]))
        self.assertTrue((df["atr"].iloc[14:] > 0).all())

    def test_long_entry_on_band_break(self):
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:60].any())
        self.assertTrue(df["long_entry"].any())
        # The first entry bar is a genuine cross above the upper band.
        i = int(np.argmax(df["long_entry"].to_numpy()))
        self.assertGreater(df["c"].iloc[i], df["vwap_upper"].iloc[i])
        self.assertLessEqual(df["c"].iloc[i - 1], df["vwap_upper"].iloc[i - 1])

    def test_short_entry_on_band_break(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:60].any())
        self.assertTrue(df["short_entry"].any())
        i = int(np.argmax(df["short_entry"].to_numpy()))
        self.assertLess(df["c"].iloc[i], df["vwap_lower"].iloc[i])
        self.assertGreaterEqual(df["c"].iloc[i - 1], df["vwap_lower"].iloc[i - 1])

    def test_exit_columns_direct(self):
        rows = pd.DataFrame({
            "c": [100.0, 101.0, 101.0, 99.0, 99.0, 101.0],
            "vwap": [100.0] * 6,
            "vwap_upper": [100.0] * 6,
            "vwap_lower": [100.0] * 6,
        })
        df = signals.add_signals(rows)
        # Row 1: close crosses above the upper band -> long entry.
        self.assertTrue(df["long_entry"].iloc[1])
        # Row 3: close crosses below VWAP -> long exit. With the
        # degenerate bands (upper == lower == VWAP == 100) it also
        # crosses below the lower band -> short entry on the same bar.
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertTrue(df["short_entry"].iloc[3])
        # Row 5: close crosses above VWAP -> short exit; it also
        # crosses above the upper band -> long entry on the same bar.
        self.assertTrue(df["short_exit"].iloc[5])
        self.assertTrue(df["long_entry"].iloc[5])

    def test_short_entry_direct(self):
        rows = pd.DataFrame({
            "c": [100.0, 99.0, 99.0, 101.0],
            "vwap": [100.0] * 4,
            "vwap_upper": [100.0] * 4,
            "vwap_lower": [100.0] * 4,
        })
        df = signals.add_signals(rows)
        self.assertTrue(df["short_entry"].iloc[1])
        self.assertTrue(df["short_exit"].iloc[3])
        self.assertFalse(df["long_entry"].iloc[1])

    def test_no_entry_before_warmup(self):
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:46].any())
        self.assertFalse(df["short_entry"].iloc[:46].any())

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        # Flat: close == VWAP == both bands exactly, never strictly
        # outside, so no entry and no exit ever fires.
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
        for col in ("vwap", "vwap_upper", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["vwap"].isna().all())


if __name__ == "__main__":
    unittest.main()
