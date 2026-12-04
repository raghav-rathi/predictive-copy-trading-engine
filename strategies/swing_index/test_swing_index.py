"""Wilder Swing Index tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.swing_index import indicators, risk, signals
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


class TestSwingIndex(unittest.TestCase):
    def test_registered(self):
        self.assertIn("swing_index", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["swing_index"]
        self.assertEqual(spec.slug, "swing_index")
        self.assertEqual(spec.warmup_bars, 60)
        self.assertIn("Swing Index", spec.description)
        self.assertIn("jeroenbouma", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_si_math_hand_computed_branch3(self):
        # Bar 0: O=100 H=102 L=99 C=101 (reference bar only).
        # Bar 1: O=101 H=103 L=100 C=102, Cy=101, Oy=100.
        # A=|103-101|=2, B=|100-101|=1, C=3, D=1.
        # A < max(B,C)=3 and B < C -> R = C + 0.25*D = 3.25.
        # K = max(2,1) = 2. num = 1 + 0.5*1 + 0.25*1 = 1.75.
        # SI = 50*1.75/3.25*2/3 = 17.9487179... with T=3.
        df = _frame([101.0, 102.0], opens=[100.0, 101.0],
                    highs=[102.0, 103.0], lows=[99.0, 100.0])
        t_lim = pd.Series([3.0, 3.0])
        si = indicators.swing_index_values(df["o"], df["h"], df["l"], df["c"], t_lim)
        self.assertTrue(np.isnan(si.iloc[0]))
        self.assertAlmostEqual(si.iloc[1], 17.9487179, places=4)

    def test_si_math_hand_computed_branch1(self):
        # Bar 1: Cy=100, Oy=100, O=108, H=110, L=108, C=109.
        # A=10, B=8, C=2, D=0. A >= max(B,C)=8 -> R = 10-4+0 = 6.
        # K=10. num = 9 + 0.5*1 + 0 = 9.5.
        # SI = 50*9.5/6*10/3 = 263.8888889 with T=3.
        df = _frame([100.0, 109.0], opens=[100.0, 108.0],
                    highs=[100.0, 110.0], lows=[100.0, 108.0])
        t_lim = pd.Series([3.0, 3.0])
        si = indicators.swing_index_values(df["o"], df["h"], df["l"], df["c"], t_lim)
        self.assertAlmostEqual(si.iloc[1], 263.8888889, places=4)

    def test_si_math_hand_computed_branch2(self):
        # Bar 1: Cy=100, Oy=99, O=98, H=100, L=95, C=97.
        # A=0, B=5, C=5, D=1. A < max(B,C); B >= C -> R = 5-0+0.25 = 5.25.
        # K=5. num = -3 + 0.5*(-1) + 0.25*1 = -3.25.
        # SI = 50*(-3.25)/5.25*5/3 = -51.587302 with T=3.
        df = _frame([100.0, 97.0], opens=[99.0, 98.0],
                    highs=[100.0, 100.0], lows=[99.0, 95.0])
        t_lim = pd.Series([3.0, 3.0])
        si = indicators.swing_index_values(df["o"], df["h"], df["l"], df["c"], t_lim)
        self.assertAlmostEqual(si.iloc[1], -51.587302, places=4)

    def test_asi_is_cumsum_of_si(self):
        df = indicators.add_indicators(_random_walk_frame(n=300))
        si = df["si"].fillna(0.0)
        pd.testing.assert_series_equal(
            df["asi"], si.cumsum(), check_names=False)

    def test_flat_frame_si_zero(self):
        df = indicators.add_indicators(_flat_frame())
        # Flat bars: R == 0 -> SI 0, ASI flat 0.
        self.assertTrue((df["si"].iloc[1:] == 0.0).all())
        self.assertTrue((df["asi"] == 0.0).all())

    def test_swing_extremes_are_prior_20(self):
        df = indicators.add_indicators(_random_walk_frame(n=300))
        i = 100
        self.assertAlmostEqual(
            df["asi_high_20"].iloc[i], df["asi"].iloc[i - 20:i].max())
        self.assertAlmostEqual(
            df["asi_low_20"].iloc[i], df["asi"].iloc[i - 20:i].min())
        self.assertTrue(df["asi_high_20"].iloc[:20].isna().all())

    def test_t_limit_is_3x_atr(self):
        df = indicators.add_indicators(_random_walk_frame(n=300))
        pd.testing.assert_series_equal(
            df["t_limit"], 3.0 * df["atr"], check_names=False)

    def test_long_entry_on_rise(self):
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:60].any())
        self.assertTrue(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        for i in df.index[df["long_entry"]]:
            row = df.loc[i]
            self.assertGreater(row["asi"], row["asi_high_20"])
            self.assertGreater(row["c"], row["ema_20"])

    def test_short_entry_on_fall(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:60].any())
        self.assertTrue(df["short_entry"].any())
        self.assertFalse(df["long_entry"].any())
        for i in df.index[df["short_entry"]]:
            row = df.loc[i]
            self.assertLess(row["asi"], row["asi_low_20"])
            self.assertLess(row["c"], row["ema_20"])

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

    def test_exit_columns_direct(self):
        # Row 0: ASI below its prior high (no entry). Row 1: ASI
        # breaks above the prior high -> long entry. Row 2: still
        # above, no repeat. Row 3: ASI breaks below the prior low
        # -> long exit AND short entry (flip: price is below
        # EMA(20)). Row 4: still below the low, no repeat. Row 5:
        # ASI breaks above the prior high -> short exit (price
        # below EMA(20), so no long entry).
        rows = pd.DataFrame([
            dict(asi=98.0, asi_high_20=99.0, asi_low_20=90.0, c=105.0, ema_20=104.0),
            dict(asi=100.0, asi_high_20=99.0, asi_low_20=90.0, c=105.0, ema_20=104.0),
            dict(asi=101.0, asi_high_20=100.0, asi_low_20=90.0, c=106.0, ema_20=105.0),
            dict(asi=89.0, asi_high_20=101.0, asi_low_20=90.0, c=100.0, ema_20=106.0),
            dict(asi=88.0, asi_high_20=101.0, asi_low_20=89.0, c=99.0, ema_20=106.0),
            dict(asi=103.0, asi_high_20=102.0, asi_low_20=88.0, c=100.0, ema_20=106.0),
        ])
        df = signals.add_signals(rows)
        # Row 0 is below the prior high -> no long entry.
        self.assertFalse(df["long_entry"].iloc[0])
        # Row 1 breaks above the prior high -> long entry.
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[2])
        # Row 3 breaks below the prior low -> long exit + short entry.
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertTrue(df["short_entry"].iloc[3])
        self.assertFalse(df["short_entry"].iloc[4])
        # Row 5 breaks above the prior high -> short exit, no long
        # entry (price below EMA(20)).
        self.assertTrue(df["short_exit"].iloc[5])
        self.assertFalse(df["long_entry"].iloc[5])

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

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = _run(_frame(closes))
        df2 = _run(_frame(closes + [300.0] * 50))
        for col in ("asi", "si", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["asi_high_20"].isna().all())


if __name__ == "__main__":
    unittest.main()
