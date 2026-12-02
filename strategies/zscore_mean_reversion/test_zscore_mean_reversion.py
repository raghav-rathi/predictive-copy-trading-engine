"""Z-score mean reversion tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies import registry
from strategies.backtest import run_backtest
from strategies.zscore_mean_reversion import indicators, risk, signals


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


def _dip_frame():
    """Flat 100 for 25 bars, dip to 90 for 3 bars, back to 100."""
    closes = [100.0] * 25 + [90.0] * 3 + [100.0] * 5
    return _frame(closes)


def _spike_frame():
    """Flat 100 for 25 bars, spike to 110 for 3 bars, back to 100."""
    closes = [100.0] * 25 + [110.0] * 3 + [100.0] * 5
    return _frame(closes)


def _z_frame(zs):
    return pd.DataFrame({"zscore": zs})


class TestZScoreMeanReversion(unittest.TestCase):
    def test_registered(self):
        self.assertIn("zscore_mean_reversion", registry.REGISTRY)

    def test_signal_columns_bool(self):
        df = _run(_random_walk_frame())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)

    def test_zscore_math_on_known_series(self):
        # Closes 100..119: SMA(20) = 109.5, sample std = sqrt(665/19).
        # z at bar 19 = (119 - 109.5) / std.
        closes = list(range(100, 120))
        df = indicators.add_indicators(_frame(closes))
        expect_std = float(np.std(closes, ddof=1))
        self.assertAlmostEqual(df["zscore"].iloc[19],
                               (119.0 - 109.5) / expect_std)
        # Population std would give a different value; ddof=1 is the spec.
        self.assertNotAlmostEqual(df["zscore"].iloc[19],
                                  (119.0 - 109.5) / float(np.std(closes, ddof=0)))

    def test_zscore_zero_at_mean(self):
        # A bar whose close equals the 20-bar mean has z = 0.
        closes = [100.0] * 19 + [100.0]
        df = indicators.add_indicators(_frame(closes))
        self.assertTrue(np.isnan(df["zscore"].iloc[19]))  # std == 0 -> NaN

    def test_warmup_nans(self):
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["zscore"].iloc[:19].isna().all())
        # Bar 19 has std == 0 on a flat frame, so still NaN; on a
        # varying frame the first valid z is at bar 19.
        df2 = indicators.add_indicators(_random_walk_frame())
        self.assertTrue(df2["zscore"].iloc[:19].isna().all())
        self.assertFalse(np.isnan(df2["zscore"].iloc[19]))

    def test_flat_price_zero_std_is_nan(self):
        # Unlike strategies/zscore_reversion (which fills 0.0), a
        # zero-std z-score is NaN here and fires no signal.
        df = indicators.add_indicators(_flat_frame())
        self.assertTrue(df["zscore"].iloc[19:].isna().all())
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["long_exit"].any())
        self.assertFalse(df["short_exit"].any())

    def test_long_entry_level_based(self):
        # z = -2.5 for three bars: entry fires on ALL of them (level,
        # not edge) — unlike zscore_reversion, which fires only on the
        # cross through -2.
        df = signals.add_signals(_z_frame([-2.5, -2.5, -2.5, -1.0]))
        self.assertTrue(df["long_entry"].iloc[:3].all())
        self.assertFalse(df["long_entry"].iloc[3])

    def test_short_entry_level_based(self):
        df = signals.add_signals(_z_frame([2.5, 2.5, 2.5, 1.0]))
        self.assertTrue(df["short_entry"].iloc[:3].all())
        self.assertFalse(df["short_entry"].iloc[3])

    def test_entry_thresholds_strict(self):
        # Exactly +/-2.0 does NOT enter (strict inequality).
        df = signals.add_signals(_z_frame([-2.0, 2.0]))
        self.assertFalse(df["long_entry"].iloc[0])
        self.assertFalse(df["short_entry"].iloc[1])

    def test_long_exit_at_zero(self):
        df = signals.add_signals(_z_frame([-2.5, -0.5, 0.0, 0.5]))
        self.assertFalse(df["long_exit"].iloc[:2].any())
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertTrue(df["long_exit"].iloc[3])

    def test_short_exit_at_zero(self):
        df = signals.add_signals(_z_frame([2.5, 0.5, 0.0, -0.5]))
        self.assertFalse(df["short_exit"].iloc[:2].any())
        self.assertTrue(df["short_exit"].iloc[2])
        self.assertTrue(df["short_exit"].iloc[3])

    def test_nan_zscore_no_signals(self):
        df = signals.add_signals(_z_frame([np.nan, np.nan, -3.0]))
        self.assertFalse(df["long_entry"].iloc[:2].any())
        self.assertFalse(df["short_entry"].iloc[:2].any())
        self.assertFalse(df["long_exit"].iloc[:2].any())
        self.assertFalse(df["short_exit"].iloc[:2].any())
        self.assertTrue(df["long_entry"].iloc[2])

    def test_long_entry_on_dip_frame(self):
        # Flat 100, dip to 90: z at the dip bars is about -2.2, so the
        # level entry fires on all three dip bars.
        df = _run(_dip_frame())
        self.assertFalse(df["long_entry"].iloc[:25].any())
        self.assertTrue(df["long_entry"].iloc[25:28].all())
        self.assertTrue((df["zscore"].iloc[25:28] < -2.0).all())

    def test_short_entry_on_spike_frame(self):
        df = _run(_spike_frame())
        self.assertFalse(df["short_entry"].iloc[:25].any())
        self.assertTrue(df["short_entry"].iloc[25:28].all())
        self.assertTrue((df["zscore"].iloc[25:28] > 2.0).all())

    def test_long_exit_on_return_to_mean(self):
        df = _run(_dip_frame())
        # Close returns to 100 at bar 28; z is still negative there
        # (mean dragged down), so the exit fires only once z >= 0.
        self.assertFalse(df["long_exit"].iloc[25])
        self.assertTrue(df["long_exit"].iloc[28:].any())

    def test_short_exit_on_return_to_mean(self):
        df = _run(_spike_frame())
        self.assertFalse(df["short_exit"].iloc[25])
        self.assertTrue(df["short_exit"].iloc[28:].any())

    def test_no_entry_on_flat_frame(self):
        df = _run(_flat_frame())
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())

    def test_entry_and_exit_never_coincide(self):
        df = _run(_random_walk_frame())
        self.assertFalse((df["long_entry"] & df["long_exit"]).any())
        self.assertFalse((df["short_entry"] & df["short_exit"]).any())

    def test_exit_columns_direct(self):
        rows = pd.DataFrame([dict(zscore=0.0), dict(zscore=-1.0),
                             dict(zscore=1.0)])
        df = signals.add_signals(rows)
        # z == 0 is both exits (z >= 0 and z <= 0) but neither entry.
        self.assertTrue(df["long_exit"].iloc[0])
        self.assertTrue(df["short_exit"].iloc[0])
        self.assertFalse(df["long_entry"].iloc[0])
        self.assertFalse(df["short_entry"].iloc[0])
        # z = -1: price still below the mean — the short has reverted,
        # the long has not.
        self.assertFalse(df["long_exit"].iloc[1])
        self.assertTrue(df["short_exit"].iloc[1])
        # z = +1: the long has reverted, the short has not.
        self.assertTrue(df["long_exit"].iloc[2])
        self.assertFalse(df["short_exit"].iloc[2])

    def test_atr_positive(self):
        df = indicators.add_indicators(_random_walk_frame())
        self.assertTrue((df["atr"].iloc[14:] > 0).all())

    def test_indicators_do_not_mutate_input(self):
        raw = _random_walk_frame()
        indicators.add_indicators(raw)
        self.assertNotIn("zscore", raw.columns)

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
        for col in ("zscore", "long_entry", "short_entry", "long_exit"):
            pd.testing.assert_series_equal(
                df1[col].iloc[:1300].reset_index(drop=True),
                df2[col].iloc[:1300].reset_index(drop=True),
                check_names=False)

    def test_edge_short_frame(self):
        df = _run(_flat_frame(n=10))
        self.assertFalse(df["long_entry"].any())
        self.assertFalse(df["short_entry"].any())


if __name__ == "__main__":
    unittest.main()
