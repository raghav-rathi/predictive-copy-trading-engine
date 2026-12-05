"""True Strength Index tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.tsi_true_strength import indicators, risk, signals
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


def _ema_loop(vals, span, min_periods=None):
    """Independent span-EMA recurrence (alpha = 2/(span+1)),
    seeded at the first non-NaN value. The recurrence runs from
    the first valid input and min_periods only masks the output
    (matching pandas ewm, which computes the full recurrence
    and then masks the first min_periods-1 rows)."""
    alpha = 2.0 / (span + 1)
    out = []
    prev = None
    count = 0
    for v in vals:
        if v is None or (isinstance(v, float) and np.isnan(v)):
            out.append(np.nan)
            continue
        count += 1
        prev = float(v) if prev is None else alpha * float(v) + (1 - alpha) * prev
        if min_periods is not None and count < min_periods:
            out.append(np.nan)
        else:
            out.append(prev)
    return np.array(out, dtype=float)


class TestTsiTrueStrength(unittest.TestCase):
    def test_registered(self):
        self.assertIn("tsi_true_strength", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["tsi_true_strength"]
        self.assertEqual(spec.slug, "tsi_true_strength")
        self.assertEqual(spec.warmup_bars, 100)
        self.assertIn("True Strength", spec.description)
        self.assertIn("wikipedia", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_ramp_tsi_is_100(self):
        # Constant +1 moves: m = 1, |m| = 1, both double EMAs are
        # exactly 1 once warmed up, so TSI = 100 and signal = 100.
        closes = [100.0 + i for i in range(200)]
        df = indicators.add_indicators(_frame(closes))
        self.assertTrue(df["tsi"].iloc[:37].isna().all())
        self.assertAlmostEqual(df["tsi"].iloc[37], 100.0, places=9)
        self.assertAlmostEqual(df["tsi"].iloc[199], 100.0, places=9)
        self.assertTrue(df["tsi_signal"].iloc[:43].isna().all())
        self.assertAlmostEqual(df["tsi_signal"].iloc[43], 100.0, places=9)
        self.assertAlmostEqual(df["tsi_signal"].iloc[199], 100.0, places=9)

    def test_flat_series_tsi_is_zero(self):
        # m = 0 everywhere: denominator is exactly 0, the guard
        # must yield TSI = 0 (not NaN, not inf), signal 0, no entries.
        df = _run(_frame([100.0] * 300))
        self.assertTrue(df["tsi"].iloc[:37].isna().all())
        self.assertTrue((df["tsi"].iloc[37:] == 0.0).all())
        self.assertTrue((df["tsi_signal"].iloc[43:] == 0.0).all())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_tsi_matches_independent_recurrence(self):
        df = indicators.add_indicators(_random_walk_frame())
        c = df["c"].to_numpy(dtype=float)
        m = np.concatenate([[np.nan], np.diff(c)])
        num = _ema_loop(_ema_loop(m, 25, 25), 13, 13)
        den = _ema_loop(_ema_loop(np.abs(m), 25, 25), 13, 13)
        expect = 100.0 * num / den
        got = df["tsi"].to_numpy(dtype=float)
        # Compare only where both are valid (bar 60+, well past
        # the double-EMA warmup), avoiding min_periods masking.
        np.testing.assert_allclose(got[60:], expect[60:], rtol=1e-9, atol=1e-9)

    def test_signals_direct(self):
        # Row 1: cross above signal with TSI > 0 -> long entry.
        # Row 2: cross below signal -> long exit.
        # Row 3: cross above signal with TSI > 0 -> long entry.
        # Row 4: cross below signal with TSI < 0 -> short entry
        #        (and a zero-line cross -> long exit).
        # Row 5: cross above signal with TSI > 0 -> long entry
        #        (and a zero-line cross -> short exit).
        # Row 6: cross below signal with TSI < 0 -> short entry.
        # Row 7: cross above signal but TSI < 0 -> NO long entry
        #        (zero-line filter), but a short exit.
        rows = pd.DataFrame([
            dict(tsi=-5.0, tsi_signal=-3.0),
            dict(tsi=2.0, tsi_signal=0.0),
            dict(tsi=1.0, tsi_signal=3.0),
            dict(tsi=4.0, tsi_signal=2.0),
            dict(tsi=-1.0, tsi_signal=1.0),
            dict(tsi=0.5, tsi_signal=-0.5),
            dict(tsi=-3.0, tsi_signal=-1.0),
            dict(tsi=-1.0, tsi_signal=-2.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertFalse(df["short_entry"].iloc[1])
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertFalse(df["long_entry"].iloc[2])
        self.assertTrue(df["long_entry"].iloc[3])
        self.assertTrue(df["short_entry"].iloc[4])
        self.assertTrue(df["long_exit"].iloc[4])
        self.assertFalse(df["long_entry"].iloc[4])
        self.assertTrue(df["long_entry"].iloc[5])
        self.assertTrue(df["short_exit"].iloc[5])
        self.assertTrue(df["short_entry"].iloc[6])
        self.assertFalse(df["long_entry"].iloc[7])
        self.assertTrue(df["short_exit"].iloc[7])

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

    def test_no_entry_before_signal_warmup(self):
        # TSI is valid at bar 37, its signal at bar 43; a cross
        # needs two valid rows, so nothing can fire before bar 44.
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:44].any())
        self.assertFalse(df["short_entry"].iloc[:44].any())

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
        self.assertEqual(risk.WARMUP, 100)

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
        for col in ("tsi", "tsi_signal", "long_entry", "short_entry",
                    "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_frame([100.0] * 10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["tsi"].isna().all())


if __name__ == "__main__":
    unittest.main()
