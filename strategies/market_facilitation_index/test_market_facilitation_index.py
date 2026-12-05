"""Bill Williams Market Facilitation Index tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.market_facilitation_index import indicators, risk, signals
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
        "v": rng.integers(50, 200, n).astype(float),
    })


def _squat_sequence_frame():
    """Hand-built bar sequence (see test comments for the arithmetic):
    b0 base, b1 Green, b2 Fade, b3 Squat, b4 long-entry resolution,
    b5 Fake, b6 Fade (long exit), b7 Squat, b8 short-entry resolution,
    b9 Fade (short exit)."""
    return _frame(
        closes=[9.0, 13.0, 11.0, 12.0, 14.0, 15.0, 12.5, 12.8, 12.0, 12.0],
        highs=[10.0, 14.0, 12.0, 13.0, 15.0, 16.0, 14.0, 13.5, 12.6, 12.1],
        lows=[8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 12.0, 12.5, 11.5, 11.9],
        vols=[100.0, 200.0, 150.0, 300.0, 400.0, 100.0, 80.0, 200.0, 300.0, 100.0],
    )


class TestMarketFacilitationIndex(unittest.TestCase):
    def test_registered(self):
        self.assertIn("market_facilitation_index", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["market_facilitation_index"]
        self.assertEqual(spec.slug, "market_facilitation_index")
        self.assertEqual(spec.warmup_bars, 30)
        self.assertIn("Facilitation", spec.description)
        self.assertIn("luxalgo.com", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_mfi_hand_computed(self):
        df = indicators.add_indicators(_squat_sequence_frame())
        # b0: (10-8)/100 = 0.02; b1: (14-9)/200 = 0.025;
        # b2: (12-10)/150 = 0.01333; b3: (13-11)/300 = 0.00667.
        self.assertAlmostEqual(df["mfi"].iloc[0], 0.02, places=12)
        self.assertAlmostEqual(df["mfi"].iloc[1], 0.025, places=12)
        self.assertAlmostEqual(df["mfi"].iloc[2], 2 / 150, places=12)
        self.assertAlmostEqual(df["mfi"].iloc[3], 2 / 300, places=12)

    def test_classification_hand_computed(self):
        df = indicators.add_indicators(_squat_sequence_frame())
        self.assertTrue(df["is_green"].iloc[1])   # MFI up + V up
        self.assertTrue(df["is_fade"].iloc[2])    # MFI down + V down
        self.assertTrue(df["is_squat"].iloc[3])   # MFI down + V up
        self.assertTrue(df["is_green"].iloc[4])   # MFI up + V up
        self.assertTrue(df["is_fake"].iloc[5])    # MFI up + V down
        self.assertTrue(df["is_fade"].iloc[6])    # MFI down + V down
        self.assertTrue(df["is_squat"].iloc[7])   # MFI down + V up
        # Exactly one class per bar (bar 0: none).
        cls = df[["is_green", "is_fade", "is_fake", "is_squat"]].sum(axis=1)
        self.assertEqual(cls.iloc[0], 0)
        self.assertTrue((cls.iloc[1:] == 1).all())

    def test_squat_high_low_forward_fill(self):
        df = indicators.add_indicators(_squat_sequence_frame())
        self.assertTrue(np.isnan(df["squat_high"].iloc[2]))
        self.assertEqual(df["squat_high"].iloc[3], 13.0)
        self.assertEqual(df["squat_low"].iloc[3], 11.0)
        self.assertEqual(df["squat_high"].iloc[6], 13.0)  # still b3's squat
        self.assertEqual(df["squat_high"].iloc[7], 13.5)  # b7's squat
        self.assertEqual(df["squat_low"].iloc[7], 12.5)

    def test_zero_volume_mfi_zero(self):
        df = indicators.add_indicators(_frame(
            closes=[10.0, 11.0, 12.0],
            highs=[11.0, 12.0, 13.0], lows=[9.0, 10.0, 11.0],
            vols=[0.0, 100.0, 0.0]))
        self.assertEqual(df["mfi"].iloc[0], 0.0)
        self.assertEqual(df["mfi"].iloc[2], 0.0)
        self.assertFalse(np.isnan(df["mfi"]).any())

    def test_long_entry_on_squat_resolution(self):
        df = _run(_squat_sequence_frame())
        self.assertTrue(df["long_entry"].iloc[4])
        # b4: prev squat, close 14 > squat high 13, volume 400 > 300.
        self.assertFalse(df["long_entry"].iloc[5])

    def test_short_entry_on_squat_resolution(self):
        df = _run(_squat_sequence_frame())
        self.assertTrue(df["short_entry"].iloc[8])
        # b8: prev squat, close 12 < squat low 12.5, volume 300 > 200.
        self.assertFalse(df["short_entry"].iloc[9])

    def test_exits_on_fade(self):
        df = _run(_squat_sequence_frame())
        self.assertTrue(df["long_exit"].iloc[6])   # b6 is a Fade bar
        self.assertTrue(df["short_exit"].iloc[9])  # b9 is a Fade bar
        self.assertFalse(df["long_exit"].iloc[5])  # b5 is Fake, not Fade

    def test_exit_on_failed_breakout(self):
        # Long leg: squat at b1, resolution up at b2, then a bar
        # closing below the squat bar's low (no Fade involved).
        df = _run(_frame(
            closes=[10.0, 11.0, 12.0, 9.0],
            highs=[11.0, 12.0, 13.0, 10.0],
            lows=[9.0, 10.0, 11.0, 8.0],
            vols=[100.0, 200.0, 300.0, 50.0]))
        # b1: MFI (12-10)/200=0.01 < b0 0.02, V up -> Squat.
        self.assertTrue(df["is_squat"].iloc[1])
        # b2 does not resolve (close 12 is not above squat high 12),
        # so no entry fires; b3 closes 9 < squat low 10, and b3 is a
        # Fake bar (MFI up, V down), not a Fade — so the exit below
        # is purely the failed-breakout leg.
        self.assertFalse(df["long_entry"].iloc[2])
        self.assertFalse(df["is_fade"].iloc[3])
        self.assertTrue(df["long_exit"].iloc[3])

    def test_signals_direct(self):
        rows = pd.DataFrame([
            dict(c=10.0, h=11.0, l=9.0, v=100.0, is_squat=False, is_fade=False,
                 squat_high=np.nan, squat_low=np.nan),
            dict(c=11.0, h=12.0, l=10.0, v=200.0, is_squat=True, is_fade=False,
                 squat_high=12.0, squat_low=10.0),
            dict(c=13.0, h=13.0, l=11.0, v=300.0, is_squat=False, is_fade=False,
                 squat_high=12.0, squat_low=10.0),
            dict(c=9.0, h=10.0, l=8.0, v=50.0, is_squat=False, is_fade=True,
                 squat_high=12.0, squat_low=10.0),
            dict(c=8.0, h=9.0, l=7.0, v=150.0, is_squat=True, is_fade=False,
                 squat_high=9.0, squat_low=7.0),
            dict(c=6.0, h=7.0, l=5.0, v=200.0, is_squat=False, is_fade=False,
                 squat_high=9.0, squat_low=7.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[2])   # squat + close>high + vol up
        self.assertTrue(df["long_exit"].iloc[3])    # Fade bar
        self.assertTrue(df["short_entry"].iloc[5])  # squat + close<low + vol up
        self.assertFalse(df["short_entry"].iloc[2])

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

    def test_no_entry_before_indicators_valid(self):
        # The earliest possible entry is bar 2 (a squat needs a prior
        # bar, and the entry needs the bar after the squat); the
        # harness enforces WARMUP at execution (see the smoke test).
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:2].any())
        self.assertFalse(df["short_entry"].iloc[:2].any())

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
        # The harness must not execute any trade before WARMUP bars.
        if len(res.trades):
            entry_idx = (res.trades["entry_t"] - 1_700_000_000_000) // 3_600_000
            self.assertTrue((entry_idx >= risk.WARMUP).all())

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = _run(_frame(closes))
        df2 = _run(_frame(closes + [300.0] * 50))
        for col in ("mfi", "is_squat", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_frame([100.0] * 5))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["is_squat"].any())


if __name__ == "__main__":
    unittest.main()
