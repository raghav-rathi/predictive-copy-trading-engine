"""CCI +/-100 breakout (thrust) tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.cci_system import indicators, risk, signals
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


def _jump_frame():
    """Flat 100 for 25 bars, jump to 110 for 3 bars, back to 100."""
    closes = [100.0] * 25 + [110.0] * 3 + [100.0] * 5
    return _frame(closes)


def _drop_frame():
    """Flat 100 for 25 bars, drop to 90 for 3 bars, back to 100."""
    closes = [100.0] * 25 + [90.0] * 3 + [100.0] * 5
    return _frame(closes)


def _jump_and_hold_frame():
    """Flat 100 for 25 bars, then 110 for 30 bars (CCI decays inside)."""
    closes = [100.0] * 25 + [110.0] * 30
    return _frame(closes)


def _drop_and_hold_frame():
    """Flat 100 for 25 bars, then 90 for 30 bars (CCI decays inside)."""
    closes = [100.0] * 25 + [90.0] * 30
    return _frame(closes)


class TestCciSystem(unittest.TestCase):
    def test_registered(self):
        self.assertIn("cci_system", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["cci_system"]
        self.assertEqual(spec.slug, "cci_system")
        self.assertEqual(spec.warmup_bars, 40)
        self.assertIn("100", spec.description)
        self.assertIn("stockcharts", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_cci_math_on_known_series(self):
        # Flat 100 for 20 bars, then 110: at bar 19 the window is all
        # 100s, so md = 0 and CCI = 0. At bar 20 the window is
        # 19x100 + 110: SMA = 100.5, md = 0.95,
        # CCI = 9.5 / (0.015 * 0.95) = 666.67.
        closes = [100.0] * 20 + [110.0]
        df = indicators.add_indicators(_frame(closes))
        self.assertAlmostEqual(df["cci"].iloc[19], 0.0)
        self.assertAlmostEqual(df["cci"].iloc[20], 666.6666667, places=4)

    def test_cci_formula_independent_loop(self):
        # Recompute CCI with an explicit per-window loop (no pandas
        # rolling apply) and compare on a random walk.
        df = indicators.add_indicators(_random_walk_frame(n=300))
        tp = (df["h"] + df["l"] + df["c"]) / 3.0
        for i in (25, 60, 150, 299):
            window = tp.iloc[i - 19:i + 1].to_numpy()
            sma = window.mean()
            md = np.mean(np.abs(window - sma))
            expect = (window[-1] - sma) / (0.015 * md) if md != 0 else 0.0
            self.assertAlmostEqual(df["cci"].iloc[i], expect, places=6)

    def test_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["cci"].iloc[:19].isna().all())
        self.assertFalse(np.isnan(df["cci"].iloc[19]))

    def test_flat_price_zero_md(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertAlmostEqual(df["cci"].iloc[19], 0.0)
        self.assertAlmostEqual(df["cci"].iloc[100], 0.0)

    def test_cci_uses_typical_price(self):
        # Closes flat at 100 but highs rise 100+i, lows flat 100, so
        # TP = 100 + i/3 rises linearly. For a linear TP the CCI is
        # constant: (9.5/3) / (0.015 * 5/3) = 126.67.
        n = 40
        closes = [100.0] * n
        highs = [100.0 + i for i in range(n)]
        lows = [100.0] * n
        df = indicators.add_indicators(_frame(closes, highs=highs, lows=lows))
        self.assertAlmostEqual(df["cci"].iloc[19], 126.6666667, places=4)
        self.assertGreater(df["cci"].iloc[30], 100.0)

    def test_atr_column(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertIn("atr", df.columns)
        self.assertTrue(df["atr"].iloc[:13].isna().all())
        self.assertFalse(np.isnan(df["atr"].iloc[13]))
        self.assertTrue((df["atr"].iloc[14:] > 0).all())

    def test_long_entry_on_breakout(self):
        df = _run(_jump_frame())
        self.assertFalse(df["long_entry"].iloc[:25].any())
        self.assertTrue(df["long_entry"].iloc[25])
        # CCI stays above +100 on bars 26-27 but there is no new cross.
        self.assertFalse(df["long_entry"].iloc[26])
        self.assertFalse(df["long_entry"].iloc[27])
        self.assertGreater(df["cci"].iloc[25], 100.0)

    def test_short_entry_on_breakdown(self):
        df = _run(_drop_frame())
        self.assertFalse(df["short_entry"].iloc[:25].any())
        self.assertTrue(df["short_entry"].iloc[25])
        self.assertFalse(df["short_entry"].iloc[26])
        self.assertFalse(df["short_entry"].iloc[27])
        self.assertLess(df["cci"].iloc[25], -100.0)

    def test_long_exit_when_cci_falls_back_inside(self):
        # After the jump, CCI decays as the window fills with 110s:
        # 111.11 at bar 30, 95.24 at bar 31 -> exit fires at bar 31.
        df = _run(_jump_and_hold_frame())
        self.assertFalse(df["long_exit"].iloc[:31].any())
        self.assertTrue(df["long_exit"].iloc[31])
        self.assertAlmostEqual(df["cci"].iloc[30], 111.1111111, places=4)
        self.assertAlmostEqual(df["cci"].iloc[31], 95.2380952, places=4)

    def test_short_exit_when_cci_rises_back_inside(self):
        df = _run(_drop_and_hold_frame())
        self.assertFalse(df["short_exit"].iloc[:31].any())
        self.assertTrue(df["short_exit"].iloc[31])
        self.assertAlmostEqual(df["cci"].iloc[30], -111.1111111, places=4)
        self.assertAlmostEqual(df["cci"].iloc[31], -95.2380952, places=4)

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["long_exit"].any())
        self.assertFalse(df["short_exit"].any())

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())
        self.assertFalse((df["long_entry"] & df["short_entry"]).any())

    def test_exit_columns_direct(self):
        rows = pd.DataFrame([dict(c=100.0, cci=150.0),
                             dict(c=100.0, cci=120.0),
                             dict(c=100.0, cci=90.0),
                             dict(c=100.0, cci=80.0),
                             dict(c=100.0, cci=-120.0),
                             dict(c=100.0, cci=-90.0),
                             dict(c=100.0, cci=0.0)])
        df = signals.add_signals(rows)
        # CCI falls back below +100 at index 2 -> long exit.
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertFalse(df["long_exit"].iloc[1])
        # CCI rises back above -100 at index 5 -> short exit.
        self.assertTrue(df["short_exit"].iloc[5])
        self.assertFalse(df["short_exit"].iloc[4])
        # No long entries: CCI never crosses above +100 from inside.
        self.assertFalse(df["long_entry"].any())
        # The drop from 80 to -120 at index 4 IS a cross below -100,
        # so a short entry legitimately fires there.
        self.assertTrue(df["short_entry"].iloc[4])
        self.assertFalse(df["short_entry"].iloc[5])

    def test_entry_columns_direct(self):
        rows = pd.DataFrame([dict(c=100.0, cci=50.0),
                             dict(c=100.0, cci=80.0),
                             dict(c=100.0, cci=150.0),
                             dict(c=100.0, cci=120.0),
                             dict(c=100.0, cci=-50.0),
                             dict(c=100.0, cci=-150.0),
                             dict(c=100.0, cci=-120.0)])
        df = signals.add_signals(rows)
        self.assertTrue(df["long_entry"].iloc[2])
        self.assertFalse(df["long_entry"].iloc[3])
        self.assertTrue(df["short_entry"].iloc[5])
        self.assertFalse(df["short_entry"].iloc[6])
        # Falling back inside +100 at index 4 is a long exit, not a
        # short entry (different level).
        self.assertTrue(df["long_exit"].iloc[4])
        self.assertFalse(df["short_entry"].iloc[4])

    def test_no_entry_before_cci_exists(self):
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:19].any())
        self.assertFalse(df["short_entry"].iloc[:19].any())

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
        self.assertEqual(risk.WARMUP, 40)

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

    def test_no_lookahead_flat(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_no_lookahead_future_jump(self):
        closes = list(100 * np.exp(np.cumsum(
            np.random.default_rng(3).normal(0.0005, 0.01, 1300))))
        df1 = _run(_frame(closes))
        df2 = _run(_frame(closes + [300.0] * 50))
        for col in ("cci", "long_entry", "short_entry", "long_exit",
                    "short_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["cci"].isna().all())

    def test_differs_from_cci_extreme(self):
        # cci_extreme enters on the RETURN through -100 (cross above);
        # this system enters on the push THROUGH +100. On the jump
        # frame the breakout entry fires at bar 25, where the
        # extreme system would NOT enter long (CCI never went below
        # -100 first).
        df = _run(_jump_frame())
        self.assertTrue(df["long_entry"].iloc[25])
        self.assertFalse(df["short_entry"].iloc[25])


if __name__ == "__main__":
    unittest.main()
