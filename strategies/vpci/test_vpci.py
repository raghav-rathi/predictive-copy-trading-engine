"""Volume Price Confirmation Indicator (VPCI) tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.vpci import indicators, risk, signals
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
        "v": rng.uniform(50.0, 150.0, n),
    })


def _rise_frame():
    """Flat 100 (v=100) for 60 bars, then +0.5/bar for 80 bars
    with volume rising 2/bar from 102: volume confirms the rise."""
    closes = [100.0] * 60 + [100.0 + 0.5 * i for i in range(1, 81)]
    vols = [100.0] * 60 + [100.0 + 2.0 * i for i in range(1, 81)]
    return _frame(closes, vols=vols)


def _fall_frame():
    """Flat 100 (v=100) for 60 bars, then -0.5/bar for 80 bars
    with volume rising 2/bar from 102: volume confirms the fall."""
    closes = [100.0] * 60 + [100.0 - 0.5 * i for i in range(1, 81)]
    vols = [100.0] * 60 + [100.0 + 2.0 * i for i in range(1, 81)]
    return _frame(closes, vols=vols)


def _vwma_loop(values, weights, n, i):
    """Hand-rolled VWMA: sum(v*w)/sum(w) over the window ending at i."""
    num = sum(values[j] * weights[j] for j in range(i - n + 1, i + 1))
    den = sum(weights[j] for j in range(i - n + 1, i + 1))
    return num / den


def _sma_loop(values, n, i):
    return sum(values[j] for j in range(i - n + 1, i + 1)) / n


class TestVpci(unittest.TestCase):
    def test_registered(self):
        self.assertIn("vpci", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["vpci"]
        self.assertEqual(spec.slug, "vpci")
        self.assertEqual(spec.warmup_bars, 30)
        self.assertIn("Volume Price", spec.description)
        self.assertIn("luxalgo", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_vwma_math_hand_computed(self):
        # VWMA(5) at bar 4 by hand: (100*10 + 101*20 + 102*30
        # + 103*40 + 104*50) / 150 = 15400/150.
        closes = [100, 101, 102, 103, 104]
        vols = [10, 20, 30, 40, 50]
        df = indicators.add_indicators(_frame(closes, vols=vols))
        self.assertAlmostEqual(df["vwma_5"].iloc[4], 15400.0 / 150.0, places=6)
        self.assertAlmostEqual(df["sma_5"].iloc[4], 102.0, places=6)
        self.assertAlmostEqual(df["vpr"].iloc[4], (15400.0 / 150.0) / 102.0, places=6)
        self.assertTrue(df["vwma_5"].iloc[:4].isna().all())

    def test_vpci_math_hand_computed(self):
        # 25-bar rising frame, volume rising with price. Recompute
        # every component at bar 24 with plain loops.
        closes = [100.0 + i for i in range(25)]
        vols = [100.0 + 5.0 * i for i in range(25)]
        df = indicators.add_indicators(_frame(closes, vols=vols))
        i = 24
        vwma20 = _vwma_loop(closes, vols, 20, i)
        sma20 = _sma_loop(closes, 20, i)
        vwma5 = _vwma_loop(closes, vols, 5, i)
        sma5 = _sma_loop(closes, 5, i)
        smav5 = _sma_loop(vols, 5, i)
        smav20 = _sma_loop(vols, 20, i)
        vpc = vwma20 - sma20
        vpr = vwma5 / sma5
        vm = smav5 / smav20
        vpci = vpc * vpr * vm
        self.assertAlmostEqual(df["vwma_20"].iloc[i], vwma20, places=6)
        self.assertAlmostEqual(df["sma_20"].iloc[i], sma20, places=6)
        self.assertAlmostEqual(df["vpc"].iloc[i], vpc, places=6)
        self.assertAlmostEqual(df["vpr"].iloc[i], vpr, places=6)
        self.assertAlmostEqual(df["vm"].iloc[i], vm, places=6)
        self.assertAlmostEqual(df["vpci"].iloc[i], vpci, places=6)
        # Signal line: VWMA(VPCI, 5) over bars 20..24, recomputed
        # from the loop-derived VPCI values.
        vpci_vals = []
        for j in range(20, 25):
            w20 = _vwma_loop(closes, vols, 20, j)
            s20 = _sma_loop(closes, 20, j)
            w5 = _vwma_loop(closes, vols, 5, j)
            s5 = _sma_loop(closes, 5, j)
            m = _sma_loop(vols, 5, j) / _sma_loop(vols, 20, j)
            vpci_vals.append((w20 - s20) * (w5 / s5) * m)
        sig = _vwma_loop(vpci_vals, vols[20:25], 5, 4)
        self.assertAlmostEqual(df["vpci_signal"].iloc[i], sig, places=6)

    def test_vpci_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["vwma_20"].iloc[:19].isna().all())
        self.assertFalse(np.isnan(df["vwma_20"].iloc[19]))
        self.assertTrue(df["vpci"].iloc[:19].isna().all())
        # Signal needs 5 VPCI values after VPCI itself is valid.
        self.assertTrue(df["vpci_signal"].iloc[:23].isna().all())
        self.assertFalse(np.isnan(df["vpci_signal"].iloc[23]))

    def test_vpci_zero_on_flat_constant_volume(self):
        # Constant price and constant volume: VWMA == SMA, so the
        # whole indicator is exactly 0.
        df = indicators.add_indicators(_flat_frame())
        self.assertAlmostEqual(df["vpci"].iloc[100], 0.0)
        self.assertAlmostEqual(df["vpci_signal"].iloc[100], 0.0)

    def test_vpci_sign_on_trend(self):
        df = indicators.add_indicators(_rise_frame())
        self.assertGreater(df["vpci"].iloc[-1], 0)
        df2 = indicators.add_indicators(_fall_frame())
        self.assertLess(df2["vpci"].iloc[-1], 0)

    def test_long_entry_on_rise(self):
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:60].any())
        self.assertTrue(df["long_entry"].any())
        for i in df.index[df["long_entry"]]:
            row = df.loc[i]
            self.assertGreater(row["vpci"], 0)
            self.assertGreater(row["vpci"], row["vpci_signal"])

    def test_short_entry_on_fall(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:60].any())
        self.assertTrue(df["short_entry"].any())
        for i in df.index[df["short_entry"]]:
            row = df.loc[i]
            self.assertLess(row["vpci"], 0)
            self.assertLess(row["vpci"], row["vpci_signal"])

    def test_entry_needs_vpci_sign(self):
        # VPCI crosses above its signal line but VPCI is still
        # negative: no long entry (volume still confirming
        # distribution); the cross still fires a short exit.
        rows = pd.DataFrame([
            dict(vpci=-2.0, vpci_signal=-1.0),
            dict(vpci=-0.5, vpci_signal=-1.0),
        ])
        df = signals.add_signals(rows)
        self.assertFalse(df["long_entry"].iloc[1])
        self.assertTrue(df["short_exit"].iloc[1])

    def test_exit_columns_direct(self):
        # Cross below on row 1 -> long exit; cross above on row 3
        # -> short exit.
        rows = pd.DataFrame([
            dict(vpci=1.0, vpci_signal=0.0),
            dict(vpci=-1.0, vpci_signal=0.0),
            dict(vpci=-2.0, vpci_signal=0.0),
            dict(vpci=1.0, vpci_signal=0.0),
        ])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_exit"].iloc[1])
        self.assertFalse(df["long_exit"].iloc[2])
        self.assertFalse(df["long_exit"].iloc[3])
        self.assertTrue(df["short_exit"].iloc[3])
        self.assertFalse(df["short_exit"].iloc[1])

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

    def test_no_entry_before_warmup(self):
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:24].any())
        self.assertFalse(df["short_entry"].iloc[:24].any())

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["long_exit"].any())
        self.assertFalse(df["short_exit"].any())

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
        for col in ("vpci", "vpci_signal", "long_entry", "short_entry",
                    "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["vpci"].isna().all())


if __name__ == "__main__":
    unittest.main()
