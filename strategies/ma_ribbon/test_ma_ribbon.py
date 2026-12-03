"""Moving Average Ribbon tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.ma_ribbon import indicators, risk, signals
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


def _ema_recursive(closes, n):
    """Hand-rolled EMA definition: y0 = x0, y_t = a*x_t + (1-a)*y_{t-1}."""
    alpha = 2.0 / (n + 1)
    y = closes[0]
    out = [y]
    for x in closes[1:]:
        y = alpha * x + (1 - alpha) * y
        out.append(y)
    return out


class TestMaRibbon(unittest.TestCase):
    def test_registered(self):
        self.assertIn("ma_ribbon", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["ma_ribbon"]
        self.assertEqual(spec.slug, "ma_ribbon")
        self.assertEqual(spec.warmup_bars, 55)
        self.assertIn("ribbon", spec.description)
        self.assertIn("investopedia", spec.source_url)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())

    def test_ema_math_hand_computed(self):
        closes = [100, 102, 101, 103, 105, 104, 106, 108, 107, 109,
                  111, 110, 112, 114, 113, 115, 117, 116, 118, 120, 122]
        df = indicators.add_indicators(_frame(closes))
        expect_10 = _ema_recursive([float(x) for x in closes], 10)
        self.assertAlmostEqual(df["ema_10"].iloc[9], expect_10[9], places=6)
        self.assertAlmostEqual(df["ema_10"].iloc[19], expect_10[19], places=6)
        # rib_1 aliases ema_10; rib_8 aliases ema_45 (NaN until bar 44).
        pd.testing.assert_series_equal(df["rib_1"], df["ema_10"], check_names=False)
        self.assertTrue(df["rib_8"].iloc[:44].isna().all())

    def test_ribbon_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["ema_10"].iloc[:9].isna().all())
        self.assertFalse(np.isnan(df["ema_10"].iloc[9]))
        self.assertTrue(df["ema_45"].iloc[:44].isna().all())
        self.assertFalse(np.isnan(df["ema_45"].iloc[44]))

    def test_ribbon_flat_series(self):
        df = indicators.add_indicators(_flat_frame())
        for span in (10, 15, 20, 25, 30, 35, 40, 45):
            self.assertAlmostEqual(df[f"ema_{span}"].iloc[100], 100.0)

    def test_ribbon_ordering_on_trend(self):
        df = indicators.add_indicators(_rise_frame())
        # On a steady rise the ribbon fans out fastest-on-top.
        last = df.iloc[-1]
        self.assertGreater(last["rib_1"], last["rib_2"])
        self.assertGreater(last["rib_2"], last["rib_3"])
        self.assertGreater(last["rib_7"], last["rib_8"])

    def test_atr_column(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertIn("atr", df.columns)
        self.assertTrue(df["atr"].iloc[:13].isna().all())
        self.assertFalse(np.isnan(df["atr"].iloc[13]))
        self.assertTrue((df["atr"].iloc[14:] > 0).all())

    def test_long_entry_on_ordered_ribbon(self):
        df = _run(_rise_frame())
        self.assertFalse(df["long_entry"].iloc[:60].any())
        self.assertTrue(df["long_entry"].any())
        # Every entry bar is fully ordered with price above rib_1.
        for i in df.index[df["long_entry"]]:
            row = df.loc[i]
            self.assertGreater(row["rib_1"], row["rib_2"])
            self.assertGreater(row["rib_7"], row["rib_8"])
            self.assertGreater(row["c"], row["rib_1"])

    def test_long_entry_once_per_regime(self):
        df = _run(_rise_frame())
        # One clean uptrend regime -> exactly one long entry.
        self.assertEqual(int(df["long_entry"].sum()), 1)

    def test_short_entry_on_inverted_ribbon(self):
        df = _run(_fall_frame())
        self.assertFalse(df["short_entry"].iloc[:60].any())
        self.assertTrue(df["short_entry"].any())
        for i in df.index[df["short_entry"]]:
            row = df.loc[i]
            self.assertLess(row["rib_1"], row["rib_2"])
            self.assertLess(row["rib_7"], row["rib_8"])
            self.assertLess(row["c"], row["rib_1"])

    def test_short_entry_once_per_regime(self):
        df = _run(_fall_frame())
        self.assertEqual(int(df["short_entry"].sum()), 1)

    def test_exit_columns_direct(self):
        # Rows 0-2: ribbon fully ascending, price above rib_1.
        # Row 3: rib_1 dips below rib_2 -> long exit.
        # Rows 4-5: ribbon fully descending; row 5 rib_1 pops above
        # rib_2 -> short exit.
        rows = pd.DataFrame([
            dict(c=105.0, rib_1=104.0, rib_2=103.0, rib_3=102.0, rib_4=101.0,
                 rib_5=100.0, rib_6=99.0, rib_7=98.0, rib_8=97.0),
            dict(c=106.0, rib_1=105.0, rib_2=104.0, rib_3=103.0, rib_4=102.0,
                 rib_5=101.0, rib_6=100.0, rib_7=99.0, rib_8=98.0),
            dict(c=107.0, rib_1=106.0, rib_2=105.0, rib_3=104.0, rib_4=103.0,
                 rib_5=102.0, rib_6=101.0, rib_7=100.0, rib_8=99.0),
            dict(c=100.0, rib_1=104.0, rib_2=105.0, rib_3=104.0, rib_4=103.0,
                 rib_5=102.0, rib_6=101.0, rib_7=100.0, rib_8=99.0),
            dict(c=95.0, rib_1=96.0, rib_2=97.0, rib_3=98.0, rib_4=99.0,
                 rib_5=100.0, rib_6=101.0, rib_7=102.0, rib_8=103.0),
            dict(c=96.0, rib_1=98.0, rib_2=97.0, rib_3=98.0, rib_4=99.0,
                 rib_5=100.0, rib_6=101.0, rib_7=102.0, rib_8=103.0),
        ])
        df = signals.add_signals(rows)
        # Row 0 is the first ordered bar -> long entry.
        self.assertTrue(df["long_entry"].iloc[0])
        self.assertFalse(df["long_entry"].iloc[1])
        # Row 3 breaks the order -> long exit, no short entry
        # (ribbon is not fully descending: rib_2 > rib_3 fails... it
        # is descending rib_1<rib_2? rib_3=104 < rib_2=105 ok, but
        # rib_1=104 is not < rib_2's pair chain? rib_1 104 < 105 yes,
        # rib_2 105 > rib_3 104 breaks descending).
        self.assertTrue(df["long_exit"].iloc[3])
        self.assertFalse(df["short_entry"].iloc[3])
        # Row 4 is the first fully-descending bar -> short entry.
        self.assertTrue(df["short_entry"].iloc[4])
        # Row 5: rib_1 crosses above rib_2 -> short exit.
        self.assertTrue(df["short_exit"].iloc[5])

    def test_no_entry_before_warmup(self):
        df = _run(_random_walk_frame())
        self.assertFalse(df["long_entry"].iloc[:44].any())
        self.assertFalse(df["short_entry"].iloc[:44].any())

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
        self.assertEqual(risk.WARMUP, 55)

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
        for col in ("rib_1", "rib_8", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertTrue(df["rib_8"].isna().all())


if __name__ == "__main__":
    unittest.main()
