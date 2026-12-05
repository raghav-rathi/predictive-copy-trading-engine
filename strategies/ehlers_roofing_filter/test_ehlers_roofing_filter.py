"""Roofing Filter tests. Network-free, synthetic data only."""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.ehlers_roofing_filter import indicators, risk, signals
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


class TestRoofingFilter(unittest.TestCase):
    def test_registered(self):
        self.assertIn("ehlers_roofing_filter", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["ehlers_roofing_filter"]
        self.assertEqual(spec.slug, "ehlers_roofing_filter")
        self.assertEqual(spec.warmup_bars, 120)
        self.assertIn("Roofing", spec.description)
        self.assertIn("RoofingFilter", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_constants_hand_computed(self):
        # alpha1 = (cos(5.3025deg) + sin(5.3025deg) - 1) / cos(5.3025deg).
        ang = math.radians(0.707 * 360.0 / 48)
        expect_a = (math.cos(ang) + math.sin(ang) - 1.0) / math.cos(ang)
        self.assertAlmostEqual(indicators._hp_alpha(), expect_a, places=12)
        self.assertAlmostEqual(indicators._hp_alpha(), 0.0885134795, places=9)
        # SuperSmoother(10): a1 = exp(-1.414*pi/10).
        a1 = math.exp(-1.414 * math.pi / 10)
        b1 = 2 * a1 * math.cos(math.radians(1.414 * 180.0 / 10))
        c1, c2, c3 = indicators._ss_coeffs()
        self.assertAlmostEqual(c2, b1, places=12)
        self.assertAlmostEqual(c3, -a1 * a1, places=12)
        self.assertAlmostEqual(c1, 1 - c2 - c3, places=12)
        self.assertAlmostEqual(c1, 0.2531353032, places=9)

    def test_step_response_hand_computed(self):
        # Price steps 100 -> 110 at bar 50 (P = (H+L)/2 = close here).
        # HP[50] = (1-alpha1/2)^2 * (110 - 2*100 + 100) = k0 * 10.
        # Roof[50] = c1 * (HP[50] + 0) / 2.
        closes = np.concatenate([np.full(50, 100.0), np.full(250, 110.0)])
        df = indicators.add_indicators(_frame(closes))
        a = indicators._hp_alpha()
        k0 = (1 - a / 2) ** 2
        c1, _, _ = indicators._ss_coeffs()
        self.assertAlmostEqual(df["hp"].iloc[50], k0 * 10, places=9)
        self.assertAlmostEqual(df["roof"].iloc[50], c1 * k0 * 10 / 2, places=9)
        # The step fires exactly one long entry, on the step bar.
        df = signals.add_signals(df)
        self.assertEqual(int(df["long_entry"].sum()), 1)
        self.assertTrue(df["long_entry"].iloc[50])

    def test_flat_series_zero(self):
        df = _run(_frame([100.0] * 300))
        self.assertTrue((df["hp"] == 0.0).all())
        self.assertTrue((df["roof"] == 0.0).all())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_linear_trend_killed(self):
        # A pure linear ramp has zero second difference, so the
        # high-pass output (and hence Roof) decays to ~0 after the
        # start-up transient.
        df = indicators.add_indicators(_frame(np.linspace(100, 200, 300)))
        self.assertLess(np.abs(df["roof"].iloc[120:]).max(), 0.01)

    def test_sine_48_same_period_leading(self):
        # On a clean 48-bar sine the Roof oscillates at the same
        # 48-bar period (zero crossings 24 bars apart) and leads
        # price by ~8 bars (high-pass lead), correlation > 0.95.
        i = np.arange(600)
        closes = 100 + 5 * np.sin(2 * np.pi * i / 48)
        df = indicators.add_indicators(_frame(closes))
        r = df["roof"].to_numpy()[200:]
        p = closes[200:]
        sg = np.sign(r)
        zc = np.where(np.diff(sg) != 0)[0]
        self.assertTrue((np.diff(zc) == 24).all())
        best_shift, best_cc = 0, -2.0
        for s in range(-24, 25):
            if s >= 0:
                cc = np.corrcoef(r[s:], p[:len(p) - s])[0, 1]
            else:
                cc = np.corrcoef(r[:s], p[-s:])[0, 1]
            if cc > best_cc:
                best_shift, best_cc = s, cc
        self.assertEqual(best_shift, -8)
        self.assertGreater(best_cc, 0.95)

    def test_roof_formula_matches_independent_loop(self):
        # Recompute HP/Roof from the published recurrences in the
        # test itself and compare to the module output.
        df = indicators.add_indicators(_random_walk_frame(n=400))
        p = ((df["h"] + df["l"]) / 2).to_numpy(dtype=float)
        a = indicators._hp_alpha()
        c1, c2, c3 = indicators._ss_coeffs()
        k0 = (1 - a / 2) ** 2
        k1 = 2 * (1 - a)
        k2 = (1 - a) ** 2
        hp = np.zeros(400)
        roof = np.zeros(400)
        for i in range(400):
            p0 = p[i]
            p1 = p[i - 1] if i >= 1 else p[0]
            p2 = p[i - 2] if i >= 2 else p[0]
            hp[i] = (k0 * (p0 - 2 * p1 + p2)
                     + k1 * (hp[i - 1] if i >= 1 else 0.0)
                     - k2 * (hp[i - 2] if i >= 2 else 0.0))
            roof[i] = (c1 * (hp[i] + (hp[i - 1] if i >= 1 else 0.0)) / 2
                       + c2 * (roof[i - 1] if i >= 1 else 0.0)
                       + c3 * (roof[i - 2] if i >= 2 else 0.0))
        np.testing.assert_allclose(df["hp"].to_numpy(), hp, rtol=1e-12)
        np.testing.assert_allclose(df["roof"].to_numpy(), roof, rtol=1e-12)

    def test_cross_on_hump(self):
        # A slow sine hump (rise then fall) must produce both a long
        # and a short zero-cross.
        i = np.arange(400)
        closes = 100 + 10 * np.sin(2 * np.pi * i / 200)
        df = _run(_frame(closes))
        self.assertTrue(df["long_entry"].any())
        self.assertTrue(df["short_entry"].any())

    def test_signals_direct(self):
        rows = pd.DataFrame({"roof": [-1.0, 0.5, 0.7, -0.2, -0.5, 0.3]})
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[2])
        self.assertTrue(df["short_exit"].iloc[1])
        self.assertTrue(df["short_entry"].iloc[3])
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertFalse(df["short_entry"].iloc[4])
        self.assertTrue(df["long_entry"].iloc[5])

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
        self.assertEqual(risk.WARMUP, 120)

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
        for col in ("hp", "roof", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_frame([100.0] * 10))
        self.assertTrue(np.isfinite(df["roof"]).all())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())


if __name__ == "__main__":
    unittest.main()
