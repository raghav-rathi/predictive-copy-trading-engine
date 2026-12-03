"""Know Sure Thing (KST) oscillator tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.kst_oscillator import indicators, risk, signals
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


def _jump_frame():
    """Flat 100 for 60 bars, then a step to 110 held flat."""
    closes = [100.0] * 60 + [110.0] * 40
    return _frame(closes)


def _dip_frame():
    """Flat 100 for 60 bars, then a step to 90 held flat."""
    closes = [100.0] * 60 + [90.0] * 40
    return _frame(closes)


class TestKstOscillator(unittest.TestCase):
    def test_registered(self):
        self.assertIn("kst_oscillator", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["kst_oscillator"]
        self.assertEqual(spec.slug, "kst_oscillator")
        self.assertEqual(spec.warmup_bars, 50)
        self.assertIn("KST", spec.description)
        self.assertIn("stockcharts", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_kst_hand_computed(self):
        # Step from 100 to 110 at bar 60: every ROC(10/15/20/30) is
        # 100*(110/100-1) = 10 at bar 60, so KST = 1*10+2*10+3*10+4*10 = 100.
        df = indicators.add_indicators(_jump_frame())
        self.assertAlmostEqual(df["kst"].iloc[60], 100.0, places=6)
        # At bar 70 ROC(10) has rolled off (c[60]=110), so
        # KST = 0 + 2*10 + 3*10 + 4*10 = 90.
        self.assertAlmostEqual(df["kst"].iloc[70], 90.0, places=6)
        # At bar 90 all ROCs have rolled off: KST = 0.
        self.assertAlmostEqual(df["kst"].iloc[90], 0.0, places=6)

    def test_kst_flat_series(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue((df["kst"].iloc[40:] == 0).all())
        self.assertTrue((df["kst_signal"].iloc[50:] == 0).all())

    def test_kst_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["kst"].iloc[:30].isna().all())
        self.assertFalse(np.isnan(df["kst"].iloc[30]))
        self.assertTrue(df["kst_signal"].iloc[:38].isna().all())
        self.assertFalse(np.isnan(df["kst_signal"].iloc[38]))

    def test_kst_signal_is_sma_of_kst(self):
        df = indicators.add_indicators(_jump_frame())
        expect = df["kst"].iloc[52:61].mean()
        self.assertAlmostEqual(df["kst_signal"].iloc[60], expect, places=6)

    def test_long_entry_on_cross_up_below_zero(self):
        # After the step up, KST jumps positive — no long (needs KST < 0).
        # A dip step down then a recovery gives KST < 0 crossing up.
        closes = ([100.0] * 60 + [90.0] * 40
                  + [90.0 + 0.5 * i for i in range(1, 41)])
        df = _run(_frame(closes))
        self.assertTrue(df["long_entry"].any())
        first = int(df["long_entry"].idxmax())
        self.assertLess(df["kst"].iloc[first], 0)

    def test_short_entry_on_cross_down_above_zero(self):
        closes = ([100.0] * 60 + [110.0] * 40
                  + [110.0 - 0.5 * i for i in range(1, 41)])
        df = _run(_frame(closes))
        self.assertTrue(df["short_entry"].any())
        first = int(df["short_entry"].idxmax())
        self.assertGreater(df["kst"].iloc[first], 0)

    def test_zero_side_condition_blocks_entry(self):
        # KST crosses up while KST > 0: no long entry.
        rows = pd.DataFrame([
            dict(c=100.0, kst=-1.0, kst_signal=0.0),
            dict(c=100.0, kst=1.0, kst_signal=0.0),
            dict(c=100.0, kst=2.0, kst_signal=0.0),
            dict(c=100.0, kst=-1.0, kst_signal=0.0),
            dict(c=100.0, kst=-2.0, kst_signal=0.0),
        ])
        df = signals.add_signals(rows)
        # Row 1: cross up but KST +1 > 0 -> NO long entry.
        self.assertFalse(df["long_entry"].iloc[1])
        # Row 3: cross down but KST -1 < 0 -> NO short entry.
        self.assertFalse(df["short_entry"].iloc[3])
        # Exits are unfiltered: row 1 is a short exit, row 3 a long exit.
        self.assertTrue(df["short_exit"].iloc[1])
        self.assertTrue(df["long_exit"].iloc[3])

    def test_long_entry_direct(self):
        rows = pd.DataFrame([
            dict(c=100.0, kst=-5.0, kst_signal=-4.0),
            dict(c=100.0, kst=-3.0, kst_signal=-4.0),
            dict(c=100.0, kst=-2.0, kst_signal=-4.0),
            dict(c=100.0, kst=-5.0, kst_signal=-4.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[2])
        self.assertTrue(df["long_exit"].iloc[3])

    def test_short_entry_direct(self):
        rows = pd.DataFrame([
            dict(c=100.0, kst=5.0, kst_signal=4.0),
            dict(c=100.0, kst=3.0, kst_signal=4.0),
            dict(c=100.0, kst=2.0, kst_signal=4.0),
            dict(c=100.0, kst=5.0, kst_signal=4.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["short_entry"].iloc[1])
        self.assertFalse(df["short_entry"].iloc[2])
        self.assertTrue(df["short_exit"].iloc[3])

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
        self.assertEqual(risk.WARMUP, 50)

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
        for col in ("kst", "kst_signal",
                    "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["kst"].isna().all())


if __name__ == "__main__":
    unittest.main()
