"""Inverse Fisher Transform of RSI(5) tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.ehlers_fisher_transform import indicators, risk, signals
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


class TestFisherTransform(unittest.TestCase):
    def test_registered(self):
        self.assertIn("ehlers_fisher_transform", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["ehlers_fisher_transform"]
        self.assertEqual(spec.slug, "ehlers_fisher_transform")
        self.assertEqual(spec.warmup_bars, 60)
        self.assertIn("Fisher", spec.description)
        self.assertIn("inverse_fisher_transform", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_wma_hand_computed(self):
        # WMA-9 of [1..9]: weights 1..9 (oldest 1, newest 9),
        # dot = 1*1+2*2+...+9*9 = 285, /45 = 6.3333.
        s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0])
        self.assertAlmostEqual(indicators.wma(s, 9).iloc[8], 285 / 45, places=9)
        self.assertTrue(indicators.wma(s, 9).iloc[:8].isna().all())

    def test_wma_newest_weighted_heaviest(self):
        # A jump on the newest bar moves WMA-9 by 9/45 of the jump.
        base = pd.Series([10.0] * 9)
        jumped = pd.Series([10.0] * 8 + [19.0])
        self.assertAlmostEqual(
            indicators.wma(jumped, 9).iloc[8] - indicators.wma(base, 9).iloc[8],
            9 * 9 / 45, places=9)

    def test_all_up_moves_ifish_near_one(self):
        # Every bar up: RSI(5) -> 100, value1 -> 5, value2 -> 5,
        # ifish -> tanh(5) = 0.999909.
        closes = [100.0 + i for i in range(60)]
        df = indicators.add_indicators(_frame(closes))
        self.assertAlmostEqual(df["rsi_5"].iloc[30], 100.0, places=9)
        self.assertAlmostEqual(df["value1"].iloc[30], 5.0, places=9)
        self.assertAlmostEqual(df["value2"].iloc[30], 5.0, places=9)
        self.assertAlmostEqual(df["ifish"].iloc[30], np.tanh(5.0), places=9)

    def test_all_down_moves_ifish_near_minus_one(self):
        closes = [100.0 - i for i in range(60)]
        df = indicators.add_indicators(_frame(closes))
        self.assertAlmostEqual(df["rsi_5"].iloc[30], 0.0, places=9)
        self.assertAlmostEqual(df["value1"].iloc[30], -5.0, places=9)
        self.assertAlmostEqual(df["ifish"].iloc[30], np.tanh(-5.0), places=9)

    def test_ifish_formula_matches_exp_definition(self):
        df = indicators.add_indicators(_random_walk_frame())
        v2 = df["value2"].to_numpy(dtype=float)
        expected = (np.exp(2 * v2) - 1) / (np.exp(2 * v2) + 1)
        got = df["ifish"].to_numpy(dtype=float)
        mask = ~np.isnan(v2)
        np.testing.assert_allclose(got[mask], expected[mask], rtol=1e-12)

    def test_ifish_bounded(self):
        df = indicators.add_indicators(_random_walk_frame())
        valid = df["ifish"].dropna()
        self.assertTrue(((valid >= -1.0) & (valid <= 1.0)).all())

    def test_warmup_nans(self):
        df = indicators.add_indicators(_random_walk_frame(n=300))
        # base.rsi() fills its leading NaNs with 0 (no gains yet), so
        # value1 is defined from bar 0 and WMA-9 first validates at
        # bar 8, not bar 12.
        self.assertTrue(df["ifish"].iloc[:8].isna().all())
        self.assertFalse(np.isnan(df["ifish"].iloc[8]))

    def test_flat_series_single_entry_then_quiet(self):
        # Flat series: RSI(5) -> 0, ifish -> tanh(-5) at bar 8, so
        # exactly one short entry (the cross below -0.5) and then
        # silence — the edge-based entry does not re-fire.
        df = _run(_frame([100.0] * 300))
        self.assertEqual(int(df["short_entry"].sum()), 1)
        self.assertEqual(int(df["long_entry"].sum()), 0)
        self.assertAlmostEqual(df["ifish"].iloc[100], np.tanh(-5.0), places=9)

    def test_signals_direct(self):
        # Hand-built ifish series: cross up at row 1, stays above,
        # cross down at row 4, stays below.
        rows = pd.DataFrame({"ifish": [0.0, 0.6, 0.7, 0.4, -0.6, -0.7, 0.0]})
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[2])
        self.assertTrue(df["short_exit"].iloc[1])
        self.assertTrue(df["short_entry"].iloc[4])
        self.assertTrue(df["long_exit"].iloc[4])
        self.assertFalse(df["short_entry"].iloc[5])
        self.assertFalse(df["long_entry"].iloc[6])
        self.assertFalse(df["short_exit"].iloc[6])

    def test_entries_edge_based(self):
        df = _run(_random_walk_frame())
        le = df["long_entry"].to_numpy()
        se = df["short_entry"].to_numpy()
        self.assertFalse((le[1:] & le[:-1]).any())
        self.assertFalse((se[1:] & se[:-1]).any())
        self.assertFalse((le & se).any())

    def test_exit_is_opposite_entry(self):
        df = _run(_random_walk_frame())
        self.assertTrue((df["long_exit"] == df["short_entry"]).all())
        self.assertTrue((df["short_exit"] == df["long_entry"]).all())

    def test_entries_fire_on_random_walk(self):
        df = _run(_random_walk_frame())
        self.assertTrue(df["long_entry"].any())
        self.assertTrue(df["short_entry"].any())

    def test_no_entry_before_first_valid_bar(self):
        # Signals can fire from the first valid ifish bar (8); the
        # harness warmup (60) gates entries, not the signal layer.
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:8].any())
        self.assertFalse(df["short_entry"].iloc[:8].any())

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
        for col in ("ifish", "value2", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        # 10 flat bars: RSI(5) -> 0, ifish -> tanh(-5) at bar 8, so
        # exactly one short entry fires (the cross below -0.5) and
        # no long entry.
        df = _run(_frame([100.0] * 10))
        self.assertFalse(df["long_entry"].any())
        self.assertEqual(int(df["short_entry"].sum()), 1)
        self.assertTrue(df["ifish"].iloc[:8].isna().all())


if __name__ == "__main__":
    unittest.main()
