"""Vortex Indicator (confirmed cross) tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies import registry
from strategies.backtest import run_backtest
from strategies.vortex_indicator import indicators, risk, signals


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


def _uptrend_frame(n=60, start=100.0, step=1.0):
    return _frame([start + step * i for i in range(n)])


def _downtrend_frame(n=60, start=160.0, step=1.0):
    return _frame([start - step * i for i in range(n)])


def _v_frame():
    """Down 30 bars then up 30 bars (a V): VI- leads, then VI+ takes over."""
    closes = [130.0 - i for i in range(30)] + [101.0 + i for i in range(30)]
    return _frame(closes)


def _peak_frame():
    """Up 30 bars then down 30 bars (a peak): VI+ leads, then VI- takes over."""
    closes = [100.0 + i for i in range(30)] + [129.0 - i for i in range(30)]
    return _frame(closes)


def _vi_frame(vi_plus, vi_minus):
    n = len(vi_plus)
    return pd.DataFrame({"vi_plus": vi_plus, "vi_minus": vi_minus,
                         "c": [100.0] * n})


class TestVortexIndicator(unittest.TestCase):
    def test_registered(self):
        self.assertIn("vortex_indicator", registry.REGISTRY)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)

    def test_vi_math_uptrend_hand_computed(self):
        # Linear +1/bar uptrend, h = c+0.5, l = c-0.5.
        # TR: bar 0 = 1.0, bars >= 1 = 1.5. VM+: bar 0 = 0, bars >= 1 = 2.0.
        # VM-: 0 everywhere.
        # Index 13: sum VM+ = 13*2 = 26, sum TR = 1 + 13*1.5 = 20.5.
        df = indicators.add_indicators(_uptrend_frame())
        self.assertAlmostEqual(df["vi_plus"].iloc[13], 26.0 / 20.5)
        self.assertAlmostEqual(df["vi_minus"].iloc[13], 0.0)
        # Index 14: window bars 1..14, sum VM+ = 14*2 = 28,
        # sum TR = 14*1.5 = 21 (bar 0's TR of 1.0 has rolled out).
        self.assertAlmostEqual(df["vi_plus"].iloc[14], 28.0 / 21.0)
        self.assertAlmostEqual(df["vi_minus"].iloc[14], 0.0)

    def test_vi_math_downtrend_mirror(self):
        df = indicators.add_indicators(_downtrend_frame())
        self.assertAlmostEqual(df["vi_minus"].iloc[13], 26.0 / 20.5)
        self.assertAlmostEqual(df["vi_plus"].iloc[13], 0.0)

    def test_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["vi_plus"].iloc[:13].isna().all())
        self.assertTrue(df["vi_minus"].iloc[:13].isna().all())
        self.assertFalse(np.isnan(df["vi_plus"].iloc[13]))
        self.assertFalse(np.isnan(df["vi_minus"].iloc[13]))

    def test_flat_price_zero_tr_sum(self):
        # Flat h/l/c: TR = 0 every bar, so the TR sum is 0 and VI is NaN.
        df = indicators.add_indicators(_frame([100.0] * 60,
                                              highs=[100.0] * 60,
                                              lows=[100.0] * 60))
        self.assertTrue(df["vi_plus"].isna().all())
        self.assertTrue(df["vi_minus"].isna().all())

    def test_long_entry_on_confirmed_cross(self):
        # VI+ crosses above VI- at index 12 and is rising there.
        df = signals.add_signals(_vi_frame(
            [0.8] * 10 + [0.9, 1.0, 1.1, 1.2],
            [1.0] * 14))
        self.assertFalse(df["long_entry"].iloc[:12].any())
        self.assertTrue(df["long_entry"].iloc[12])
        self.assertFalse(df["long_entry"].iloc[13])
        self.assertFalse(df["short_entry"].any())

    def test_short_entry_on_confirmed_cross(self):
        df = signals.add_signals(_vi_frame(
            [1.0] * 14,
            [0.8] * 10 + [0.9, 1.0, 1.1, 1.2]))
        self.assertFalse(df["short_entry"].iloc[:12].any())
        self.assertTrue(df["short_entry"].iloc[12])
        self.assertFalse(df["short_entry"].iloc[13])
        self.assertFalse(df["long_entry"].any())

    def test_no_long_entry_when_crossing_line_falling(self):
        # VI+ crosses above VI- at index 2, but VI+ fell vs the prior bar
        # (the cross was caused by VI- collapsing, not VI+ strengthening).
        df = signals.add_signals(_vi_frame(
            [0.9, 1.0, 0.95], [1.0, 1.2, 0.9]))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_no_short_entry_when_crossing_line_falling(self):
        df = signals.add_signals(_vi_frame(
            [1.0, 1.2, 0.9], [0.9, 1.0, 0.95]))
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["long_entry"].any())

    def test_no_entry_when_crossing_line_flat(self):
        # Cross up at index 2, but VI+ is flat vs the prior bar.
        df = signals.add_signals(_vi_frame(
            [0.9, 1.0, 1.0], [1.0, 1.1, 0.9]))
        self.assertFalse(df["long_entry"].any())

    def test_long_exit_on_plain_cross_down(self):
        # Exit fires on the plain cross even though VI- is falling
        # (the exit is NOT confirmation-gated).
        df = signals.add_signals(_vi_frame(
            [1.2, 1.1, 0.9], [1.0, 1.05, 1.0]))
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertFalse(df["short_entry"].iloc[2])

    def test_short_exit_on_plain_cross_up(self):
        df = signals.add_signals(_vi_frame(
            [1.0, 1.05, 1.0], [1.2, 1.1, 0.9]))
        self.assertTrue(df["short_exit"].iloc[2])
        self.assertFalse(df["long_entry"].iloc[2])

    def test_equal_lines_no_signals(self):
        df = signals.add_signals(_vi_frame([1.0] * 20, [1.0] * 20))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(df[col].any())

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_no_entry_without_cross_on_pure_uptrend(self):
        # VI+ leads from the first valid bar; with no cross there is no entry.
        df = _run(_uptrend_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_v_frame_produces_long_entry(self):
        df = _run(_v_frame())
        self.assertTrue(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_peak_frame_produces_short_entry(self):
        df = _run(_peak_frame())
        self.assertTrue(df["short_entry"].any())
        self.assertFalse(df["long_entry"].any())

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())

    def test_atr_positive(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertTrue((df["atr"].iloc[14:] > 0).all())

    def test_indicators_do_not_mutate_input(self):
        raw = _random_walk_frame()
        indicators.add_indicators(raw)
        self.assertNotIn("vi_plus", raw.columns)
        self.assertNotIn("vi_minus", raw.columns)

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
        for col in ("vi_plus", "vi_minus", "long_entry", "short_entry",
                    "long_exit"):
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
