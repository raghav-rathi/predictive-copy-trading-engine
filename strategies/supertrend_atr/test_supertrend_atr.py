"""Supertrend (ATR) tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.supertrend_atr import indicators, risk, signals
from strategies import registry
from strategies.backtest import run_backtest


def _frame(closes, highs=None, lows=None, vols=None, opens=None):
    closes = np.array(closes, dtype=float)
    n = len(closes)
    t = (1_700_000_000_000 + np.arange(n) * 3_600_000).astype("int64")
    h = np.array(highs, dtype=float) if highs is not None else closes + 1.0
    l = np.array(lows, dtype=float) if lows is not None else closes - 1.0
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


def _hand_case_frame():
    """15 flat bars at 100, then a drop to 93, then a jump to 102.

    Hand-computed (TR constant 2 -> ATR(10) = 2.0 from bar 9):
    bar 9:  basic bands 106 / 94, state +1 (close == HL2)
    bar 15: c=93, TR=8, ATR=2.6, basic 100.8 / 85.2,
            final lower ratchets to max(85.2, 94) = 94,
            close 93 < 94 -> flip to -1, line = 100.8
    bar 16: c=93, TR=2, ATR=2.54, final upper min(100.62, 100.8)
            = 100.62, stays down, line = 100.62
    bar 17: c=102, TR=10, ATR=3.286, final upper min(111.858,
            100.62) = 100.62, close 102 > 100.62 -> flip to +1
    """
    closes = [100.0] * 15 + [93.0, 93.0, 102.0]
    highs = [101.0] * 15 + [94.0, 94.0, 103.0]
    lows = [99.0] * 15 + [92.0, 92.0, 101.0]
    return _frame(closes, highs, lows)


class TestSupertrendAtr(unittest.TestCase):
    def test_registered(self):
        self.assertIn("supertrend_atr", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["supertrend_atr"]
        self.assertEqual(spec.slug, "supertrend_atr")
        self.assertEqual(spec.warmup_bars, 60)
        self.assertIn("Supertrend", spec.description)
        self.assertIn("luxalgo", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_hand_computed_bands_and_flips(self):
        df = indicators.add_indicators(_hand_case_frame())
        # ATR(10): NaN until bar 9, exactly 2.0 on the flat stretch.
        self.assertTrue(df["atr"].iloc[:9].isna().all())
        self.assertAlmostEqual(df["atr"].iloc[9], 2.0, places=9)
        self.assertAlmostEqual(df["atr"].iloc[14], 2.0, places=9)
        # Initial state up, bands 106 / 94.
        self.assertEqual(df["supertrend_dir"].iloc[9], 1.0)
        self.assertAlmostEqual(df["final_upper"].iloc[9], 106.0, places=9)
        self.assertAlmostEqual(df["final_lower"].iloc[9], 94.0, places=9)
        self.assertAlmostEqual(df["final_lower"].iloc[14], 94.0, places=9)
        # Bar 15: ATR 2.6, ratcheted lower band 94, flip to down.
        self.assertAlmostEqual(df["atr"].iloc[15], 2.6, places=9)
        self.assertAlmostEqual(df["final_lower"].iloc[15], 94.0, places=9)
        self.assertAlmostEqual(df["final_upper"].iloc[15], 100.8, places=9)
        self.assertEqual(df["supertrend_dir"].iloc[15], -1.0)
        self.assertAlmostEqual(df["supertrend"].iloc[15], 100.8, places=9)
        # Bar 16: ATR 2.54, upper ratchets down to 100.62, stays down.
        self.assertAlmostEqual(df["atr"].iloc[16], 2.54, places=9)
        self.assertAlmostEqual(df["final_upper"].iloc[16], 100.62, places=9)
        self.assertEqual(df["supertrend_dir"].iloc[16], -1.0)
        self.assertAlmostEqual(df["supertrend"].iloc[16], 100.62, places=9)
        # Bar 17: close 102 > final upper 100.62 -> flip back to up.
        self.assertAlmostEqual(df["atr"].iloc[17], 3.286, places=9)
        self.assertAlmostEqual(df["final_upper"].iloc[17], 100.62, places=9)
        self.assertEqual(df["supertrend_dir"].iloc[17], 1.0)

    def test_hand_computed_signals(self):
        df = _run(_hand_case_frame())
        self.assertTrue(df["short_entry"].iloc[15])
        self.assertTrue(df["long_exit"].iloc[15])
        self.assertTrue(df["long_entry"].iloc[17])
        self.assertTrue(df["short_exit"].iloc[17])
        self.assertFalse(df["long_entry"].iloc[15])
        self.assertFalse(df["short_entry"].iloc[17])

    def test_lower_band_ratchets_up_on_rise(self):
        # Steady rise: TR stays 2, ATR 2, basic lower = c - 6 and
        # the final lower must track it (never fall while up).
        closes = [100.0 + i for i in range(60)]
        df = indicators.add_indicators(_frame(closes))
        self.assertTrue((df["supertrend_dir"].iloc[9:] == 1.0).all())
        for i in range(10, 60):
            self.assertAlmostEqual(df["final_lower"].iloc[i],
                                   closes[i] - 6.0, places=9)
            self.assertGreaterEqual(df["final_lower"].iloc[i],
                                    df["final_lower"].iloc[i - 1])

    def test_signals_direct(self):
        rows = pd.DataFrame([
            dict(supertrend_dir=1.0),
            dict(supertrend_dir=1.0),
            dict(supertrend_dir=-1.0),
            dict(supertrend_dir=-1.0),
            dict(supertrend_dir=1.0),
        ])
        df = signals.add_signals(rows)
        # No entry on the first up bar (no prior down state).
        self.assertFalse(df["long_entry"].iloc[0])
        self.assertFalse(df["short_entry"].iloc[0])
        # Flip to down at row 2, flip back to up at row 4.
        self.assertTrue(df["short_entry"].iloc[2])
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertTrue(df["long_entry"].iloc[4])
        self.assertTrue(df["short_exit"].iloc[4])
        self.assertFalse(df["long_entry"].iloc[2])
        self.assertFalse(df["short_entry"].iloc[4])

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

    def test_flat_series_no_entries(self):
        df = _run(_frame([100.0] * 300))
        self.assertTrue((df["supertrend_dir"].iloc[9:] == 1.0).all())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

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

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = _run(_frame(closes))
        df2 = _run(_frame(closes + [300.0] * 50))
        for col in ("supertrend", "supertrend_dir", "long_entry",
                    "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_frame([100.0] * 10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["supertrend_dir"].iloc[:9].isna().all())


if __name__ == "__main__":
    unittest.main()
