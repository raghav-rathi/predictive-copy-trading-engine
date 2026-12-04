"""Rolling FFT Dominant Cycle tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.fourier_cycle import indicators, risk, signals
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


def _cycle_frame(n=300, drift=0.001, amp=0.03, period=32):
    """Rising trend + a clean sinusoidal cycle (log space)."""
    i = np.arange(n)
    closes = 100 * np.exp(drift * i + amp * np.sin(2 * np.pi * i / period))
    return _frame(closes)


class TestFourierCycle(unittest.TestCase):
    def test_registered(self):
        self.assertIn("fourier_cycle", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["fourier_cycle"]
        self.assertEqual(spec.slug, "fourier_cycle")
        self.assertEqual(spec.warmup_bars, 180)
        self.assertIn("FFT", spec.description)
        self.assertIn("quantopia", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_fft_hand_computed_pure_cosine(self):
        # Exactly 128 bars of a pure 32-bar cosine, window-aligned
        # (starts at i=0), so the rfft bin k=4 has phase ~0 and the
        # whole spectrum sits in that one bin.
        i = np.arange(128)
        closes = 100 * (1 + 0.05 * np.cos(2 * np.pi * i / 32))
        df = indicators.add_indicators(_frame(closes))
        self.assertEqual(df["dom_period"].iloc[127], 32.0)
        # Hand-computed independently: detrend + rfft on the window.
        logc = np.log(closes)
        x = np.arange(128, dtype=float)
        design = np.vstack([x, np.ones(128)]).T
        coef, *_ = np.linalg.lstsq(design, logc, rcond=None)
        y = logc - (coef[0] * x + coef[1])
        spec = np.fft.rfft(y)
        power = np.abs(spec) ** 2
        expect_conc = power[4] / power[1:].sum()
        self.assertAlmostEqual(df["spec_conc"].iloc[127], expect_conc, places=9)
        self.assertGreater(df["spec_conc"].iloc[127], 0.9)
        self.assertAlmostEqual(df["cycle_phase"].iloc[127], 0.0, places=2)

    def test_fft_period_16(self):
        i = np.arange(300)
        closes = 100 * (1 + 0.05 * np.cos(2 * np.pi * i / 16))
        df = indicators.add_indicators(_frame(closes))
        self.assertTrue((df["dom_period"].iloc[127:] == 16.0).all())

    def test_dphase_advances_one_cycle_step(self):
        i = np.arange(300)
        closes = 100 * (1 + 0.05 * np.cos(2 * np.pi * i / 32))
        df = indicators.add_indicators(_frame(closes))
        # A 32-bar cycle advances 2*pi/32 radians per bar on average
        # (the log transform adds a small second-harmonic wobble to
        # any single bar, so check the mean tightly and one bar
        # loosely).
        self.assertAlmostEqual(df["dphase"].iloc[128:].mean(),
                               2 * np.pi / 32, places=2)
        self.assertLess(abs(df["dphase"].iloc[200] - 2 * np.pi / 32), 0.01)

    def test_warmup_nans(self):
        df = indicators.add_indicators(_random_walk_frame(n=300))
        self.assertTrue(df["dom_period"].iloc[:127].isna().all())
        self.assertFalse(np.isnan(df["dom_period"].iloc[127]))
        self.assertTrue(df["ema_50"].iloc[:49].isna().all())
        self.assertFalse(np.isnan(df["ema_50"].iloc[49]))

    def test_flat_series_no_power(self):
        df = _run(_frame([100.0] * 300))
        self.assertTrue(df["dom_period"].iloc[127:].isna().all())
        self.assertTrue((df["spec_conc"].iloc[127:] == 0.0).all())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_concentration_bounded(self):
        df = indicators.add_indicators(_random_walk_frame())
        valid = df["spec_conc"].iloc[127:]
        self.assertTrue(((valid >= 0) & (valid <= 1)).all())

    def test_long_entry_on_rising_cycle(self):
        df = _run(_cycle_frame())
        self.assertTrue(df["long_entry"].any())
        for i in df.index[df["long_entry"]]:
            row = df.loc[i]
            self.assertGreater(row["cycle_phase"], -np.pi / 2)
            self.assertLess(row["cycle_phase"], np.pi / 2)
            self.assertGreater(row["dphase"], 0)
            self.assertGreater(row["spec_conc"], 0.25)
            self.assertGreater(row["c"], row["ema_50"])

    def test_long_entry_edge_based(self):
        df = _run(_cycle_frame())
        # No two consecutive long entries (one per phase turn).
        le = df["long_entry"].to_numpy()
        self.assertFalse((le[1:] & le[:-1]).any())

    def test_signals_direct(self):
        # Hand-built indicator rows: row 0 rising+strong+above ->
        # long entry; row 1 same state -> no re-entry; row 2 phase
        # stops advancing -> long exit; row 3 descending+strong+
        # below -> short entry; row 4 concentration collapses ->
        # short exit.
        rows = pd.DataFrame([
            dict(cycle_phase=-0.5, dphase=0.10, spec_conc=0.30, c=105.0, ema_50=100.0),
            dict(cycle_phase=-0.3, dphase=0.10, spec_conc=0.30, c=106.0, ema_50=100.0),
            dict(cycle_phase=-0.1, dphase=-0.05, spec_conc=0.30, c=106.0, ema_50=100.0),
            dict(cycle_phase=2.5, dphase=-0.10, spec_conc=0.30, c=95.0, ema_50=100.0),
            dict(cycle_phase=2.7, dphase=-0.10, spec_conc=0.10, c=94.0, ema_50=100.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[0])
        self.assertFalse(df["long_entry"].iloc[1])
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertTrue(df["short_entry"].iloc[3])
        self.assertTrue(df["short_exit"].iloc[4])
        self.assertFalse(df["long_entry"].iloc[3])

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

    def test_no_entry_before_warmup(self):
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:179].any())
        self.assertFalse(df["short_entry"].iloc[:179].any())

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
        self.assertEqual(risk.WARMUP, 180)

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
        for col in ("dom_period", "spec_conc", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_frame([100.0] * 10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["dom_period"].isna().all())


if __name__ == "__main__":
    unittest.main()
