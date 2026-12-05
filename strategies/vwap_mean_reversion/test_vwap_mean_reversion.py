"""Session VWAP mean-reversion tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.vwap_mean_reversion import indicators, risk, signals
from strategies import registry
from strategies.backtest import run_backtest

# 2024-01-01 00:00 UTC, an exact UTC-midnight millisecond timestamp.
DAY0 = 1_704_067_200_000


def _frame(closes, highs=None, lows=None, vols=None, opens=None, t0=1_700_000_000_000):
    closes = np.array(closes, dtype=float)
    n = len(closes)
    t = (t0 + np.arange(n) * 3_600_000).astype("int64")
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
        "t": (DAY0 + np.arange(n) * 3_600_000).astype("int64"),
        "o": o, "h": c + 0.5, "l": c - 0.5, "c": c,
        "v": np.full(n, 100.0),
    })


class TestVwapMeanReversion(unittest.TestCase):
    def test_registered(self):
        self.assertIn("vwap_mean_reversion", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["vwap_mean_reversion"]
        self.assertEqual(spec.slug, "vwap_mean_reversion")
        self.assertEqual(spec.warmup_bars, 100)
        self.assertIn("VWAP", spec.description)
        self.assertIn("prop-ledger.org", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_vwap_hand_computed_two_bars(self):
        # Bar 0: tp=(10+8+9)/3=9, V=100 -> VWAP 9.
        # Bar 1: tp=(12+10+11)/3=11, V=100 -> VWAP (900+1100)/200=10.
        df = indicators.add_indicators(_frame(
            closes=[9.0, 11.0], highs=[10.0, 12.0], lows=[8.0, 10.0],
            vols=[100.0, 100.0], t0=DAY0))
        self.assertAlmostEqual(df["vwap"].iloc[0], 9.0, places=12)
        self.assertAlmostEqual(df["vwap"].iloc[1], 10.0, places=12)

    def test_vwap_resets_at_utc_midnight(self):
        # 24 bars on day 1 at VWAP ~100, then day 2 opens with a bar
        # whose typical price is 19: VWAP must reset to 19 exactly.
        n = 30
        closes = [100.0] * 24 + [19.0] * 6
        highs = [101.0] * 24 + [20.0] * 6
        lows = [99.0] * 24 + [18.0] * 6
        vols = [100.0] * n
        df = indicators.add_indicators(_frame(
            closes, highs=highs, lows=lows, vols=vols, t0=DAY0))
        self.assertAlmostEqual(df["vwap"].iloc[23], 100.0, places=9)
        self.assertAlmostEqual(df["vwap"].iloc[24], 19.0, places=12)
        # Second bar of day 2: tp 19 again -> VWAP stays 19.
        self.assertAlmostEqual(df["vwap"].iloc[25], 19.0, places=12)

    def test_band_sd_hand_computed(self):
        # Constant deviation from VWAP -> band sd 0 once the window
        # fills; bands collapse onto VWAP.
        df = indicators.add_indicators(_frame([100.0] * 100, t0=DAY0))
        self.assertTrue(df["vwap_band_sd"].iloc[:19].isna().all())
        self.assertTrue((df["vwap_band_sd"].iloc[19:] == 0.0).all())
        self.assertTrue((df["vwap_upper"].iloc[19:] == df["vwap"].iloc[19:]).all())
        self.assertTrue((df["vwap_lower"].iloc[19:] == df["vwap"].iloc[19:]).all())

    def test_band_sd_matches_pandas_rolling(self):
        df = indicators.add_indicators(_random_walk_frame(n=300))
        dev = df["c"] - df["vwap"]
        expect = dev.rolling(20, min_periods=20).std()
        pd.testing.assert_series_equal(
            df["vwap_band_sd"], expect, check_names=False)

    def test_adx_bounded_and_causal(self):
        df = indicators.add_indicators(_random_walk_frame(n=500))
        valid = df["adx"].dropna()
        self.assertTrue(((valid >= 0) & (valid <= 100)).all())
        self.assertTrue(df["adx"].iloc[:26].isna().all())
        # A strong steady trend must eventually read as trending.
        closes = 100 * np.exp(np.arange(300) * 0.01)
        df2 = indicators.add_indicators(_frame(closes, t0=DAY0))
        self.assertGreater(df2["adx"].iloc[100:].max(), 22.0)

    def test_adx_uses_shared_base_helper(self):
        # Same inputs through base.adx must reproduce the column.
        from strategies import base as B
        df = _random_walk_frame(n=200)
        got = indicators.add_indicators(df)
        expect = B.adx(df["h"], df["l"], df["c"], 14)["adx"]
        pd.testing.assert_series_equal(got["adx"], expect, check_names=False)

    def test_long_entry_below_lower_band_low_adx(self):
        # Flat ranging closes, then a sharp dip below the lower band
        # while ADX stays low (ranging market).
        rng = np.random.default_rng(5)
        base = 100 + rng.normal(0, 0.3, 200)
        closes = np.concatenate([base, [92.0] * 3, base[:50]])
        df = _run(_frame(closes, t0=DAY0))
        self.assertTrue(df["long_entry"].any())
        for i in df.index[df["long_entry"]]:
            row = df.loc[i]
            self.assertLess(row["c"], row["vwap_lower"])
            self.assertLess(row["adx"], 22.0)

    def test_no_entry_when_adx_high(self):
        # A strong trend: ADX rises above 22, so band touches must
        # not fire even when price is far from VWAP.
        closes = 100 * np.exp(np.arange(300) * 0.01)
        df = _run(_frame(closes, t0=DAY0))
        hot = df["adx"] >= 22.0
        self.assertTrue(hot.any())
        self.assertFalse((df["long_entry"] & hot).any())
        self.assertFalse((df["short_entry"] & hot).any())

    def test_long_entry_edge_based(self):
        rng = np.random.default_rng(5)
        base = 100 + rng.normal(0, 0.3, 200)
        closes = np.concatenate([base, [92.0] * 10, base[:50]])
        df = _run(_frame(closes, t0=DAY0))
        le = df["long_entry"].to_numpy()
        self.assertFalse((le[1:] & le[:-1]).any())

    def test_signals_direct(self):
        rows = pd.DataFrame([
            dict(c=90.0, vwap=100.0, vwap_upper=104.0, vwap_lower=96.0, adx=15.0),
            dict(c=91.0, vwap=100.0, vwap_upper=104.0, vwap_lower=96.0, adx=15.0),
            dict(c=100.0, vwap=100.0, vwap_upper=104.0, vwap_lower=96.0, adx=15.0),
            dict(c=108.0, vwap=100.0, vwap_upper=104.0, vwap_lower=96.0, adx=15.0),
            dict(c=107.0, vwap=100.0, vwap_upper=104.0, vwap_lower=96.0, adx=15.0),
            dict(c=108.0, vwap=100.0, vwap_upper=104.0, vwap_lower=96.0, adx=26.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[0])   # below lower + ADX<22
        self.assertFalse(df["long_entry"].iloc[1])  # still below, not edge
        self.assertTrue(df["long_exit"].iloc[2])    # back to VWAP
        self.assertTrue(df["short_entry"].iloc[3])  # above upper + ADX<22
        self.assertFalse(df["short_entry"].iloc[4]) # still above, not edge
        self.assertTrue(df["short_exit"].iloc[5])   # ADX > 25
        self.assertFalse(df["long_entry"].iloc[3])

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

    def test_no_entry_before_indicators_valid(self):
        # Entries need both the 20-bar band (valid bar 19) and ADX
        # (valid bar 26); the harness enforces WARMUP at execution
        # (see the smoke test below). No entry may fire on NaNs.
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:26].any())
        self.assertFalse(df["short_entry"].iloc[:26].any())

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
        # The harness must not execute any trade before WARMUP bars.
        if len(res.trades):
            entry_idx = (res.trades["entry_t"] - DAY0) // 3_600_000
            self.assertTrue((entry_idx >= risk.WARMUP).all())

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = _run(_frame(closes, t0=DAY0))
        df2 = _run(_frame(closes + [300.0] * 50, t0=DAY0))
        for col in ("vwap", "vwap_upper", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_frame([100.0] * 10, t0=DAY0))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["vwap_band_sd"].isna().all())


if __name__ == "__main__":
    unittest.main()
