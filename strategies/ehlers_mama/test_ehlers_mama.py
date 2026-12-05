"""MESA Adaptive Moving Average tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.ehlers_mama import indicators, risk, signals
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


class TestMama(unittest.TestCase):
    def test_registered(self):
        self.assertIn("ehlers_mama", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["ehlers_mama"]
        self.assertEqual(spec.slug, "ehlers_mama")
        self.assertEqual(spec.warmup_bars, 120)
        self.assertIn("MAMA", spec.description)
        self.assertIn("Mama", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_bar_zero_hand_computed(self):
        # Flat 100.0 series: P0 = 100. Smooth0 = 0.4*100 = 40.
        # scale = 0.54 (Period[1] = 0). Detrender0 = 0.0962*40*0.54.
        # Q1_0 = 0.0962*Detrender0*0.54 > 0; I1_0 = 0; jQ_0 > 0.
        # I2_0 = 0.2*(0 - jQ_0) < 0, Q2_0 = 0.2*Q1_0 > 0, so
        # Phase0 = atan2(+,-) in (90, 180) and DeltaPhase = 0 - Phase0
        # < 0 -> floored to 1 -> Alpha = 0.5/1 = 0.5 (fast limit).
        # MAMA0 = 0.5*100, FAMA0 = 0.25*MAMA0.
        df = indicators.add_indicators(_frame([100.0] * 300))
        self.assertAlmostEqual(df["mama"].iloc[0], 50.0, places=9)
        self.assertAlmostEqual(df["fama"].iloc[0], 12.5, places=9)
        self.assertAlmostEqual(df["alpha"].iloc[0], 0.5, places=9)

    def test_alpha_always_in_limits(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertTrue(((df["alpha"] >= 0.05) & (df["alpha"] <= 0.5)).all())

    def test_period_estimate_in_range_after_ramp(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertTrue(((df["period"] >= 0) & (df["period"] <= 50)).all())
        late = df["period"].iloc[120:]
        self.assertTrue(((late >= 6) & (late <= 50)).all())

    def test_period_estimate_recovers_known_cycle(self):
        # The homodyne discriminator should recover a clean 40-bar
        # cycle: mean estimated period ~40 after the ramp-up.
        i = np.arange(600)
        closes = 100 + 5 * np.sin(2 * np.pi * i / 40)
        df = indicators.add_indicators(_frame(closes))
        self.assertAlmostEqual(df["period"].iloc[200:].mean(), 40.0, delta=1.0)
        self.assertAlmostEqual(df["delta_phase"].iloc[200:].mean(), 9.0, delta=0.5)

    def test_sine_wave_tracking(self):
        # MAMA tracks the 40-bar sine at the same frequency with a
        # modest lag (best cross-correlation lag <= 10 bars, i.e. a
        # quarter cycle) and retains >30% of the swing.
        i = np.arange(600)
        closes = 100 + 5 * np.sin(2 * np.pi * i / 40)
        df = indicators.add_indicators(_frame(closes))
        m = df["mama"].to_numpy()[200:]
        p = closes[200:]
        best_lag, best_cc = -1, -2.0
        for lag in range(0, 21):
            cc = np.corrcoef(m[lag:], p[:len(p) - lag])[0, 1]
            if cc > best_cc:
                best_lag, best_cc = lag, cc
        self.assertLessEqual(best_lag, 10)
        self.assertGreater(best_cc, 0.95)
        self.assertGreater(m.max() - m.min(), 0.3 * (p.max() - p.min()))

    def test_fama_lags_mama_on_trend(self):
        # Steady rise: price > MAMA > FAMA; steady fall: the mirror.
        up = np.linspace(100, 150, 200)
        dn = np.linspace(150, 100, 200)
        df = indicators.add_indicators(_frame(np.concatenate([up, dn])))
        self.assertTrue((df["mama"].iloc[120:200] > df["fama"].iloc[120:200]).all())
        self.assertTrue((df["mama"].iloc[320:400] < df["fama"].iloc[320:400]).all())
        # FAMA is further from price than MAMA on a clean trend.
        self.assertTrue((np.abs(df["fama"].iloc[120:200] - up[120:200])
                         > np.abs(df["mama"].iloc[120:200] - up[120:200])).all())

    def test_cross_on_trend_reversal(self):
        up = np.linspace(100, 150, 150)
        dn = np.linspace(150, 100, 150)
        df = _run(_frame(np.concatenate([up, dn])))
        self.assertTrue(df["long_entry"].iloc[:150].any())
        self.assertTrue(df["short_entry"].iloc[150:].any())

    def test_signals_direct(self):
        rows = pd.DataFrame([
            dict(mama=100.0, fama=99.0),
            dict(mama=101.0, fama=99.5),
            dict(mama=100.0, fama=101.0),
            dict(mama=99.0, fama=100.5),
            dict(mama=102.0, fama=100.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[0])
        self.assertFalse(df["long_entry"].iloc[1])
        self.assertTrue(df["short_entry"].iloc[2])
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertFalse(df["short_entry"].iloc[3])
        self.assertTrue(df["long_entry"].iloc[4])
        self.assertTrue(df["short_exit"].iloc[4])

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
        for col in ("mama", "fama", "alpha", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_frame([100.0] * 10))
        self.assertTrue(np.isfinite(df["mama"]).all())
        self.assertTrue(np.isfinite(df["fama"]).all())
        self.assertFalse(df["long_entry"].iloc[1:].any())


if __name__ == "__main__":
    unittest.main()
