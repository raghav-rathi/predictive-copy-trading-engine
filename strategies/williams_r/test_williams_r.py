"""Williams %R tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.williams_r import indicators, risk, signals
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


def _ramp_frame(n=30):
    """Linear ramp 10, 11, ... with h = c+1, l = c-1."""
    closes = list(range(10, 10 + n))
    return _frame(closes, highs=[c + 1 for c in closes],
                  lows=[c - 1 for c in closes])


def _dip_frame():
    """Flat 100 for 13 bars, dip to 90 for 1 bar, back to 100."""
    closes = [100.0] * 13 + [90.0] + [100.0] * 5
    return _frame(closes, highs=[c + 1 for c in closes],
                  lows=[c - 1 for c in closes])


class TestWilliamsR(unittest.TestCase):
    def test_registered(self):
        self.assertIn("williams_r", registry.REGISTRY)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)

    def test_signal_columns_no_nan(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertEqual(int(df[col].isna().sum()), 0)

    def test_indicator_columns_present(self):
        df = indicators.add_indicators(_random_walk_frame())
        for col in ("williams_r", "atr"):
            self.assertIn(col, df.columns)

    def test_wr_math_on_ramp(self):
        # Linear ramp: at bar 13, HH=24, LL=9, close=23 ->
        # %R = -100*(24-23)/(24-9) = -100/15 = -6.6667.
        df = indicators.add_indicators(_ramp_frame())
        self.assertAlmostEqual(df["williams_r"].iloc[13], -100 / 15, places=4)
        self.assertAlmostEqual(df["williams_r"].iloc[29], -100 / 15, places=4)

    def test_wr_formula_on_dip(self):
        # Bar 13: HH=101, LL=89, close=90 ->
        # %R = -100*(101-90)/(101-89) = -1100/12 = -91.6667.
        df = indicators.add_indicators(_dip_frame())
        self.assertAlmostEqual(df["williams_r"].iloc[13], -1100 / 12, places=4)

    def test_wr_formula_on_spike(self):
        closes = [100.0] * 13 + [110.0] + [100.0] * 5
        df = indicators.add_indicators(
            _frame(closes, highs=[c + 1 for c in closes],
                   lows=[c - 1 for c in closes]))
        # Bar 13: HH=111, LL=99, close=110 -> -100*(111-110)/12 = -8.3333.
        self.assertAlmostEqual(df["williams_r"].iloc[13], -100 / 12, places=4)

    def test_warmup_nans(self):
        df = indicators.add_indicators(_ramp_frame())
        self.assertTrue(df["williams_r"].iloc[:13].isna().all())
        self.assertFalse(np.isnan(df["williams_r"].iloc[13]))

    def test_flat_range_nan(self):
        # h == l == c everywhere: HH == LL, %R undefined.
        closes = [100.0] * 60
        df = indicators.add_indicators(_frame(closes, highs=closes, lows=closes))
        self.assertTrue(df["williams_r"].isna().all())

    def test_no_signals_on_fully_flat(self):
        closes = [100.0] * 60
        df = _run(_frame(closes, highs=closes, lows=closes))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(df[col].any())

    def test_wr_range_minus100_0(self):
        df = indicators.add_indicators(_random_walk_frame())
        valid = df["williams_r"].dropna()
        self.assertTrue(((valid >= -100) & (valid <= 0)).all())

    def test_wr_is_mirror_of_fast_stoch_k(self):
        # %R = fast %K - 100: same HH/LL window, same close.
        df = _random_walk_frame()
        out = indicators.add_indicators(df)
        hh = df["h"].rolling(14, min_periods=14).max()
        ll = df["l"].rolling(14, min_periods=14).min()
        fast_k = 100 * (df["c"] - ll) / (hh - ll)
        pd.testing.assert_series_equal(
            out["williams_r"], fast_k - 100, check_names=False)

    def test_atr_positive(self):
        df = indicators.add_indicators(_random_walk_frame())
        valid = df["atr"].dropna()
        self.assertTrue((valid > 0).all())

    def test_long_entry_cross_above_minus80(self):
        rows = pd.DataFrame({"williams_r": [-90.0, -85.0, -75.0]})
        df = signals.add_signals(rows)
        # Cross above -80 at bar 2 (-85 <= -80, then -75 > -80).
        self.assertTrue(df["long_entry"].iloc[2])
        self.assertFalse(df["long_entry"].iloc[1])

    def test_long_entry_is_edge_not_level(self):
        # %R sits above -80 the whole time: no cross, no entry.
        rows = pd.DataFrame({"williams_r": [-70.0, -70.0, -70.0]})
        df = signals.add_signals(rows)
        self.assertFalse(df["long_entry"].any())

    def test_short_entry_cross_below_minus20(self):
        rows = pd.DataFrame({"williams_r": [-10.0, -15.0, -25.0]})
        df = signals.add_signals(rows)
        # Cross below -20 at bar 2 (-15 >= -20, then -25 < -20).
        self.assertTrue(df["short_entry"].iloc[2])
        self.assertFalse(df["short_entry"].iloc[1])

    def test_short_entry_is_edge_not_level(self):
        rows = pd.DataFrame({"williams_r": [-30.0, -30.0, -30.0]})
        df = signals.add_signals(rows)
        self.assertFalse(df["short_entry"].any())

    def test_long_exit_is_level(self):
        # Any bar with %R >= -20 exits a long, no cross needed.
        rows = pd.DataFrame({"williams_r": [-50.0, -19.0, -30.0]})
        df = signals.add_signals(rows)
        self.assertTrue(df["long_exit"].iloc[1])
        self.assertFalse(df["long_exit"].iloc[0])
        self.assertFalse(df["long_exit"].iloc[2])
        # -20 exactly counts as reaching overbought.
        rows2 = pd.DataFrame({"williams_r": [-50.0, -20.0]})
        self.assertTrue(signals.add_signals(rows2)["long_exit"].iloc[1])

    def test_short_exit_is_level(self):
        rows = pd.DataFrame({"williams_r": [-50.0, -81.0, -30.0]})
        df = signals.add_signals(rows)
        self.assertTrue(df["short_exit"].iloc[1])
        self.assertFalse(df["short_exit"].iloc[0])
        self.assertFalse(df["short_exit"].iloc[2])
        rows2 = pd.DataFrame({"williams_r": [-50.0, -80.0]})
        self.assertTrue(signals.add_signals(rows2)["short_exit"].iloc[1])

    def test_entry_and_exit_can_coincide_on_opposite_sides(self):
        # A long entry bar (%R crosses above -80) is not a long exit:
        # -75 > -80 but still < -20.
        rows = pd.DataFrame({"williams_r": [-90.0, -85.0, -75.0]})
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[2])
        self.assertFalse(df["long_exit"].iloc[2])
        # A short entry bar is not a short exit.
        rows = pd.DataFrame({"williams_r": [-10.0, -15.0, -25.0]})
        df = signals.add_signals(rows)
        self.assertTrue(df["short_entry"].iloc[2])
        self.assertFalse(df["short_exit"].iloc[2])

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        # Constant 100 with h=101/l=99: %R = -50 forever, no crosses.
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_entries_fire_on_random_walk(self):
        df = _run(_random_walk_frame())
        self.assertGreater(int(df["long_entry"].sum()), 0)
        self.assertGreater(int(df["short_entry"].sum()), 0)
        self.assertGreater(int(df["long_exit"].sum()), 0)
        self.assertGreater(int(df["short_exit"].sum()), 0)

    def test_exit_columns_direct(self):
        rows = pd.DataFrame({"williams_r": [-50.0, -10.0, -90.0]})
        df = signals.add_signals(rows)
        # Bar 1: %R >= -20 -> long exit; also crosses below -20? No:
        # it crossed ABOVE -20, so no short entry.
        self.assertTrue(df["long_exit"].iloc[1])
        self.assertFalse(df["short_entry"].iloc[1])
        # Bar 2: %R <= -80 -> short exit.
        self.assertTrue(df["short_exit"].iloc[2])
        self.assertFalse(df["long_entry"].iloc[2])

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

    def test_no_lookahead_flat(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = _run(_frame(closes))
        df2 = _run(_frame(closes + [300.0] * 50))
        for col in ("williams_r", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())


if __name__ == "__main__":
    unittest.main()
