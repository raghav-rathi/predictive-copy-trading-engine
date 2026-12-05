"""Price Momentum Oscillator tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.pmo_price_momentum import indicators, risk, signals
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


def _custom_ema_loop(vals, period):
    """Independent Swenlin custom-EMA recurrence (alpha = 2/period),
    seeded at the first non-NaN value."""
    alpha = 2.0 / period
    out = []
    prev = None
    for v in vals:
        if v is None or (isinstance(v, float) and np.isnan(v)):
            out.append(np.nan)
            continue
        prev = float(v) if prev is None else alpha * float(v) + (1 - alpha) * prev
        out.append(prev)
    return np.array(out, dtype=float)


class TestPmoPriceMomentum(unittest.TestCase):
    def test_registered(self):
        self.assertIn("pmo_price_momentum", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["pmo_price_momentum"]
        self.assertEqual(spec.slug, "pmo_price_momentum")
        self.assertEqual(spec.warmup_bars, 150)
        self.assertIn("Price Momentum", spec.description)
        self.assertIn("wickra", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_custom_ema_alpha_is_two_over_period(self):
        # The Swenlin custom EMA uses alpha = 2/period, NOT the
        # span convention 2/(period+1). With period 35 and inputs
        # [1, 2, 3]: out[1] = 1, out[2] = 37/35, out[3] = 1431/1225.
        # (The span convention would give 38/36 at out[2].)
        s = pd.Series([np.nan, 1.0, 2.0, 3.0])
        out = indicators.custom_ema(s, 35)
        self.assertTrue(np.isnan(out.iloc[0]))
        self.assertAlmostEqual(out.iloc[1], 1.0, places=9)
        self.assertAlmostEqual(out.iloc[2], 37.0 / 35.0, places=9)
        self.assertAlmostEqual(out.iloc[3], 1431.0 / 1225.0, places=9)

    def test_hand_computed_pmo(self):
        # Closes chosen so roc = [-, 1, 2, 3] exactly:
        # 101/100 - 1 = 1%, 103.02/101 - 1 = 2%, 106.1106/103.02 - 1 = 3%.
        # smooth1 (alpha 2/35): 1, 37/35, 1431/1225.
        # PMO (alpha 0.1 on 10*smooth1): 10, 10.057142857, 10.219591837.
        closes = [100.0, 101.0, 103.02, 106.1106]
        df = indicators.add_indicators(_frame(closes))
        self.assertTrue(np.isnan(df["roc"].iloc[0]))
        self.assertAlmostEqual(df["roc"].iloc[1], 1.0, places=6)
        self.assertAlmostEqual(df["roc"].iloc[2], 2.0, places=6)
        self.assertAlmostEqual(df["roc"].iloc[3], 3.0, places=6)
        self.assertAlmostEqual(df["pmo_smooth1"].iloc[1], 1.0, places=6)
        self.assertAlmostEqual(df["pmo_smooth1"].iloc[2], 37.0 / 35.0, places=6)
        self.assertAlmostEqual(df["pmo_smooth1"].iloc[3], 1431.0 / 1225.0, places=6)
        self.assertAlmostEqual(df["pmo"].iloc[1], 10.0, places=6)
        self.assertAlmostEqual(df["pmo"].iloc[2], 10.057142857, places=6)
        self.assertAlmostEqual(df["pmo"].iloc[3], 10.219591837, places=6)

    def test_constant_growth_pmo_is_ten(self):
        # Constant +1% bars: roc = 1, smooth1 = 1, PMO = 10, and
        # the standard-EMA signal converges to 10 as well.
        closes = [100.0 * 1.01 ** i for i in range(200)]
        df = indicators.add_indicators(_frame(closes))
        self.assertAlmostEqual(df["pmo"].iloc[50], 10.0, places=6)
        self.assertAlmostEqual(df["pmo"].iloc[199], 10.0, places=6)
        self.assertTrue(df["pmo_signal"].iloc[:10].isna().all())
        self.assertAlmostEqual(df["pmo_signal"].iloc[199], 10.0, places=6)

    def test_pmo_matches_independent_recurrence(self):
        df = indicators.add_indicators(_random_walk_frame())
        roc = df["roc"].to_numpy(dtype=float)
        s1 = _custom_ema_loop(roc, 35)
        expect_pmo = _custom_ema_loop(10.0 * s1, 20)
        got_pmo = df["pmo"].to_numpy(dtype=float)
        got_s1 = df["pmo_smooth1"].to_numpy(dtype=float)
        np.testing.assert_allclose(got_s1[60:], s1[60:], rtol=1e-12, atol=1e-12)
        np.testing.assert_allclose(got_pmo[60:], expect_pmo[60:], rtol=1e-12, atol=1e-12)

    def test_flat_series_pmo_is_zero(self):
        df = _run(_frame([100.0] * 300))
        self.assertTrue((df["roc"].iloc[1:] == 0.0).all())
        self.assertTrue((df["pmo"].iloc[1:] == 0.0).all())
        self.assertTrue((df["pmo_signal"].iloc[10:] == 0.0).all())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_signals_direct(self):
        rows = pd.DataFrame([
            dict(pmo=-1.0, pmo_signal=0.0),
            dict(pmo=1.0, pmo_signal=0.0),
            dict(pmo=0.5, pmo_signal=0.5),
            dict(pmo=-0.5, pmo_signal=0.0),
            dict(pmo=0.0, pmo_signal=-0.5),
        ])
        df = signals.add_signals(rows)
        self.assertFalse(df["long_entry"].iloc[0])
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertTrue(df["short_exit"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[2])
        self.assertFalse(df["short_entry"].iloc[2])
        self.assertTrue(df["short_entry"].iloc[3])
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertTrue(df["long_entry"].iloc[4])
        self.assertTrue(df["short_exit"].iloc[4])

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

    def test_no_entry_before_signal_warmup(self):
        # PMO is valid from bar 1, its signal from bar 10; a cross
        # needs two valid rows, so nothing can fire before bar 11.
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:11].any())
        self.assertFalse(df["short_entry"].iloc[:11].any())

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
        self.assertEqual(risk.WARMUP, 150)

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
        for col in ("pmo", "pmo_signal", "long_entry", "short_entry",
                    "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_frame([100.0] * 10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["roc"].iloc[0] != df["roc"].iloc[0])  # NaN


if __name__ == "__main__":
    unittest.main()
