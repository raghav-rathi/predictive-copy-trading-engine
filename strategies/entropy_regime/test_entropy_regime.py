"""Permutation entropy regime-filter tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.entropy_regime import indicators, risk, signals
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


def _rise_frame():
    """Flat 100 for 60 bars, then +0.5 per bar for 80 bars."""
    closes = [100.0] * 60 + [100.0 + 0.5 * i for i in range(1, 81)]
    return _frame(closes)


def _fall_frame():
    """Flat 100 for 60 bars, then -0.5 per bar for 80 bars."""
    closes = [100.0] * 60 + [100.0 - 0.5 * i for i in range(1, 81)]
    return _frame(closes)


class TestEntropyRegime(unittest.TestCase):
    def test_registered(self):
        self.assertIn("entropy_regime", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["entropy_regime"]
        self.assertEqual(spec.slug, "entropy_regime")
        self.assertEqual(spec.warmup_bars, 70)
        self.assertIn("entropy", spec.description.lower())
        self.assertIn("beehiiv", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_pattern_ids_hand_computed(self):
        # Returns (1,3,2,4): ranks (0,2,1,3); Lehmer digits
        # d0=0, d1=1, d2=0 -> id = 0*6 + 1*2 + 0 = 2.
        # Returns (1,2,3,4): ranks (0,1,2,3) -> id 0.
        # Returns (4,3,2,1): ranks (3,2,1,0); d=(3,2,1) -> 23.
        # Returns (2,1,4,3): ranks (1,0,3,2); d=(1,0,1) -> 7.
        r = np.array([1.0, 3.0, 2.0, 4.0,
                      1.0, 2.0, 3.0, 4.0,
                      4.0, 3.0, 2.0, 1.0,
                      2.0, 1.0, 4.0, 3.0])
        pid = indicators.pattern_ids(r)
        self.assertTrue((pid[:3] == -1).all())
        self.assertEqual(pid[3], 2)
        self.assertEqual(pid[7], 0)
        self.assertEqual(pid[11], 23)
        self.assertEqual(pid[15], 7)

    def test_pe_zero_on_monotonic_returns(self):
        # Strictly increasing log returns: every 4-window shows the
        # same ordinal pattern (0123), so PE = 0 exactly.
        rets = 0.001 + 0.00001 * np.arange(300)
        c = 100 * np.exp(np.cumsum(rets))
        df = indicators.add_indicators(_frame(c))
        self.assertTrue(df["pe"].iloc[:59].isna().all())
        self.assertFalse(np.isnan(df["pe"].iloc[59]))
        self.assertAlmostEqual(df["pe"].iloc[100], 0.0, places=9)

    def test_pe_high_on_random_returns(self):
        # White-noise returns visit all 24 patterns near-uniformly,
        # so normalized PE is close to 1.
        df = indicators.add_indicators(_random_walk_frame(n=1500, seed=7))
        self.assertGreater(df["pe"].iloc[-1], 0.9)
        self.assertTrue(((df["pe"].iloc[59:] >= 0) & (df["pe"].iloc[59:] <= 1)).all())

    def test_pe_window_uses_57_patterns(self):
        # 60-bar window -> 57 patterns; with a hand-built return
        # series the counts must sum to 57 (checked via p sums).
        rets = np.random.default_rng(5).normal(0, 0.01, 300)
        pe = indicators.permutation_entropy(pd.Series(rets))
        # Recompute the pattern histogram at bar 100 directly.
        pid = indicators.pattern_ids(rets)
        counts = np.bincount(pid[100 - 56:101], minlength=24)
        self.assertEqual(counts.sum(), 57)
        p = counts / 57.0
        expect = -np.sum(np.where(p > 0, p * np.log(p), 0.0)) / np.log(24)
        self.assertAlmostEqual(pe.iloc[100], expect, places=9)

    def test_long_entry_on_rise(self):
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:60].any())
        self.assertTrue(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        for i in df.index[df["long_entry"]]:
            row = df.loc[i]
            self.assertGreater(row["ema_12"], row["ema_26"])
            self.assertLess(row["pe"], 0.75)

    def test_short_entry_on_fall(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:60].any())
        self.assertTrue(df["short_entry"].any())
        self.assertFalse(df["long_entry"].any())
        for i in df.index[df["short_entry"]]:
            row = df.loc[i]
            self.assertLess(row["ema_12"], row["ema_26"])
            self.assertLess(row["pe"], 0.75)

    def test_no_entry_in_high_entropy(self):
        # Random-walk frame: PE is high (>0.85) almost everywhere, so
        # EMA crosses must not produce entries while PE >= 0.75.
        df = _run(_random_walk_frame(n=1500, seed=7))
        for i in df.index[df["long_entry"] | df["short_entry"]]:
            self.assertLess(df.loc[i, "pe"], 0.75)

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["long_exit"].any())
        self.assertFalse(df["short_exit"].any())

    def test_exit_on_pe_rising(self):
        # Row 0: EMA(12) below EMA(26) (no entry). Row 1: cross up
        # + structured -> long entry. Row 2: PE > 0.85 -> long exit.
        # Row 3: cross down + structured -> short entry. Row 4:
        # PE > 0.85 -> short exit.
        rows = pd.DataFrame([
            dict(ema_12=103.0, ema_26=104.0, pe=0.5),
            dict(ema_12=105.0, ema_26=104.0, pe=0.5),
            dict(ema_12=106.0, ema_26=104.0, pe=0.9),
            dict(ema_12=104.0, ema_26=105.0, pe=0.5),
            dict(ema_12=103.0, ema_26=105.0, pe=0.9),
        ])
        df = signals.add_signals(rows)
        # Row 0: no cross -> no entry.
        self.assertFalse(df["long_entry"].iloc[0])
        # Row 1: cross up + structured -> long entry.
        self.assertTrue(df["long_entry"].iloc[1])
        # Row 2: PE > 0.85 -> long exit (no new cross).
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertFalse(df["short_entry"].iloc[2])
        # Row 3: cross down + structured -> short entry.
        self.assertTrue(df["short_entry"].iloc[3])
        # Row 4: PE > 0.85 -> short exit.
        self.assertTrue(df["short_exit"].iloc[4])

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
        self.assertEqual(risk.WARMUP, 70)

    def test_backtest_smoke(self):
        # A random walk is high-entropy, so the gate correctly
        # keeps this strategy flat (0 trades). Smoke-test on a
        # structured rise frame instead, where entries fire. The
        # rise starts at bar 100 (after the 70-bar warmup) so the
        # single EMA-cross edge is not skipped by the harness, and
        # the rise runs 200 bars so the 120-bar max hold closes
        # the trade inside the frame (an open position at the end
        # of the data is not a completed trade).
        closes = [100.0] * 100 + [100.0 + 0.5 * i for i in range(1, 201)]
        df = _run(_frame(closes))
        res = run_backtest(df, risk.RISK, coin="BTC", interval="1h",
                           warmup=risk.WARMUP, use_funding=False)
        m = res.metrics()
        self.assertIsInstance(m, dict)
        for key in ("trades", "win_rate", "net_pnl_usd", "sharpe",
                    "max_dd_pct", "expectancy_usd", "profit_factor",
                    "total_fees_usd"):
            self.assertIn(key, m)
        self.assertGreater(m["trades"], 0)

    def test_backtest_flat_on_random_walk(self):
        # High entropy -> gate closed -> zero trades. This is the
        # strategy working as designed, not a bug.
        df = _run(_random_walk_frame())
        res = run_backtest(df, risk.RISK, coin="BTC", interval="1h",
                           warmup=risk.WARMUP, use_funding=False)
        self.assertEqual(res.metrics()["trades"], 0)

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = _run(_frame(closes))
        df2 = _run(_frame(closes + [300.0] * 50))
        for col in ("pe", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["pe"].isna().all())


if __name__ == "__main__":
    unittest.main()
