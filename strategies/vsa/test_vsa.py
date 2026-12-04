"""Volume Spread Analysis (VSA) tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.vsa import indicators, risk, signals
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
    # Varying spreads: a constant spread would make narrow/wide
    # (spread vs its own 20-bar average) never fire.
    h = c + rng.uniform(0.2, 1.0, n)
    l = c - rng.uniform(0.2, 1.0, n)
    return pd.DataFrame({
        "t": (1_700_000_000_000 + np.arange(n) * 3_600_000).astype("int64"),
        "o": o, "h": h, "l": l, "c": c,
        "v": rng.uniform(50.0, 150.0, n),
    })


def _vsa_frame():
    """Hand-built frame with one of each VSA setup.

    Bars 0-19: flat (o=100, h=101, l=99, c=100, v=100).
    Bar 20: no-supply (down, narrow spread 0.8, v=50).
    Bar 21: close up -> long entry.
    Bar 22: no-demand (up, narrow spread 0.8, v=40).
    Bar 23: close down -> short entry.
    Bar 24: stopping volume (down, wide spread 4.0, v=250,
        close 101.5 above midpoint 100.5).
    Bar 25: close up -> long entry.
    Bar 26: upthrust (new 20-bar high 103.5, close 101.0 below
        midpoint 101.75, v=200).
    Bar 27: close down -> short entry.
    """
    n = 28
    o = [100.0] * n
    h = [101.0] * n
    l = [99.0] * n
    c = [100.0] * n
    v = [100.0] * n
    o[20], h[20], l[20], c[20], v[20] = 100.0, 100.4, 99.6, 99.8, 50.0
    o[21], h[21], l[21], c[21], v[21] = 99.8, 100.6, 99.5, 100.5, 100.0
    o[22], h[22], l[22], c[22], v[22] = 100.5, 100.9, 100.1, 100.8, 40.0
    o[23], h[23], l[23], c[23], v[23] = 100.8, 101.0, 100.0, 100.2, 100.0
    o[24], h[24], l[24], c[24], v[24] = 102.0, 102.5, 98.5, 101.5, 250.0
    o[25], h[25], l[25], c[25], v[25] = 101.5, 102.0, 101.0, 102.0, 100.0
    o[26], h[26], l[26], c[26], v[26] = 101.2, 103.5, 100.0, 101.0, 200.0
    o[27], h[27], l[27], c[27], v[27] = 101.0, 101.4, 100.6, 100.7, 100.0
    return _frame(c, highs=h, lows=l, vols=v, opens=o)


class TestVsa(unittest.TestCase):
    def test_registered(self):
        self.assertIn("vsa", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["vsa"]
        self.assertEqual(spec.slug, "vsa")
        self.assertEqual(spec.warmup_bars, 30)
        self.assertIn("Volume Spread", spec.description)
        self.assertIn("chartlabs", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_indicator_columns_bool(self):
        df = indicators.add_indicators(_random_walk_frame())
        for col in ("no_demand", "no_supply", "stopping_volume",
                    "upthrust", "bull_setup", "bear_setup"):
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_averages_hand_computed(self):
        df = indicators.add_indicators(_vsa_frame())
        # avg_spread at bar 20: bars 1..20 spreads = 19x2.0 + 0.8.
        self.assertAlmostEqual(df["avg_spread"].iloc[20], 38.8 / 20, places=6)
        # avg_vol at bar 24: bars 5..24 vols = 15x100 + 50+100+40+100+250.
        self.assertAlmostEqual(df["avg_vol"].iloc[24], 2040.0 / 20, places=6)
        # avg_spread at bar 24: 15x2.0 + 0.8+1.1+0.8+1.0+4.0.
        self.assertAlmostEqual(df["avg_spread"].iloc[24], 37.7 / 20, places=6)
        # avg_vol at bar 26: 13x100 + 50+100+40+100+250+100+200.
        self.assertAlmostEqual(df["avg_vol"].iloc[26], 2140.0 / 20, places=6)
        # Averages are NaN until 20 bars.
        self.assertTrue(df["avg_spread"].iloc[:19].isna().all())
        self.assertFalse(np.isnan(df["avg_spread"].iloc[19]))

    def test_setup_flags_hand_built(self):
        df = indicators.add_indicators(_vsa_frame())
        # No setup fires during the flat stretch.
        self.assertFalse(df["bull_setup"].iloc[:20].any())
        self.assertFalse(df["bear_setup"].iloc[:20].any())
        # Bar 20: no-supply only.
        self.assertTrue(df["no_supply"].iloc[20])
        self.assertFalse(df["no_demand"].iloc[20])
        self.assertFalse(df["stopping_volume"].iloc[20])
        self.assertFalse(df["upthrust"].iloc[20])
        # Bar 22: no-demand only.
        self.assertTrue(df["no_demand"].iloc[22])
        self.assertFalse(df["no_supply"].iloc[22])
        # Bar 24: stopping volume only (close above midpoint kills
        # the upthrust reading even though it is a new high).
        self.assertTrue(df["stopping_volume"].iloc[24])
        self.assertFalse(df["upthrust"].iloc[24])
        # Bar 26: upthrust only (close below midpoint kills the
        # stopping-volume reading even though volume is high).
        self.assertTrue(df["upthrust"].iloc[26])
        self.assertFalse(df["stopping_volume"].iloc[26])

    def test_entries_need_confirmation(self):
        df = _run(_vsa_frame())
        # Setup bars themselves never enter.
        self.assertFalse(df["long_entry"].iloc[20])
        self.assertFalse(df["short_entry"].iloc[22])
        self.assertFalse(df["long_entry"].iloc[24])
        self.assertFalse(df["short_entry"].iloc[26])
        # Confirmation bars enter.
        self.assertTrue(df["long_entry"].iloc[21])
        self.assertTrue(df["short_entry"].iloc[23])
        self.assertTrue(df["long_entry"].iloc[25])
        self.assertTrue(df["short_entry"].iloc[27])
        # Exactly four entries in the whole frame.
        self.assertEqual(int(df["long_entry"].sum()), 2)
        self.assertEqual(int(df["short_entry"].sum()), 2)

    def test_no_entry_without_confirmation(self):
        # Same frame, but bar 21 closes DOWN instead of up: the
        # bar-20 no-supply setup is dropped, no long entry at 21.
        # (The bar-24 stopping-volume setup still confirms at 25,
        # so exactly one long entry remains in the frame.)
        df_raw = _vsa_frame()
        df_raw.loc[21, "c"] = 99.0
        df = _run(df_raw)
        self.assertFalse(df["long_entry"].iloc[21])
        self.assertEqual(int(df["long_entry"].sum()), 1)
        self.assertTrue(df["long_entry"].iloc[25])

    def test_exits_are_opposite_entries(self):
        df = _run(_vsa_frame())
        pd.testing.assert_series_equal(df["long_exit"], df["short_entry"],
                                       check_names=False)
        pd.testing.assert_series_equal(df["short_exit"], df["long_entry"],
                                       check_names=False)

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

    def test_no_entry_before_warmup(self):
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:20].any())
        self.assertFalse(df["short_entry"].iloc[:20].any())

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["long_exit"].any())
        self.assertFalse(df["short_exit"].any())
        self.assertFalse(df["bull_setup"].any())
        self.assertFalse(df["bear_setup"].any())

    def test_atr_column(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertIn("atr", df.columns)
        self.assertTrue(df["atr"].iloc[:13].isna().all())
        self.assertFalse(np.isnan(df["atr"].iloc[13]))
        self.assertTrue((df["atr"].iloc[14:] > 0).all())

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

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        vols = list(np.random.default_rng(4).uniform(50, 150, 1300))
        df1 = _run(_frame(closes, vols=vols))
        df2 = _run(_frame(closes + [300.0] * 50,
                          vols=vols + [500.0] * 50))
        for col in ("avg_spread", "avg_vol", "no_demand", "no_supply",
                    "stopping_volume", "upthrust", "long_entry",
                    "short_entry"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["avg_spread"].isna().all())


if __name__ == "__main__":
    unittest.main()
