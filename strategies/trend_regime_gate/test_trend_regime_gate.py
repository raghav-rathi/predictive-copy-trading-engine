"""Unit tests for trend_regime_gate. Synthetic only, no network.

Run: python3 -m unittest strategies.trend_regime_gate.test_trend_regime_gate
"""

import unittest

import numpy as np
import pandas as pd

from strategies.trend_regime_gate import regime as rg


def _bars(close):
    close = np.asarray(close, float)
    return pd.DataFrame({"t": np.arange(len(close)) * 3_600_000,
                         "o": close, "h": close + 0.1, "l": close - 0.1,
                         "c": close, "v": np.ones(len(close))})


class TestEmaAndMasks(unittest.TestCase):
    def test_ema_warmup_nan_and_causal(self):
        df = _bars(np.linspace(100, 200, 300))
        e = rg.ema(df["c"], span=200)
        self.assertTrue(e.iloc[:199].isna().all())
        self.assertFalse(np.isnan(e.iloc[199]))
        # Prefix EMA must not depend on later bars.
        pd.testing.assert_series_equal(
            rg.ema(df["c"].iloc[:250], 200), e.iloc[:250])

    def test_uptrend_above_downtrend_below(self):
        above, below = rg.trend_masks(_bars(np.linspace(100, 300, 400)))
        self.assertTrue(above.iloc[250:].all())
        self.assertFalse(below.iloc[250:].any())
        above, below = rg.trend_masks(_bars(np.linspace(300, 100, 400)))
        self.assertTrue(below.iloc[250:].all())

    def test_warmup_neither(self):
        above, below = rg.trend_masks(_bars(np.linspace(100, 200, 300)))
        self.assertFalse(above.iloc[:199].any() or below.iloc[:199].any())


class TestGate(unittest.TestCase):
    def _frame(self):
        df = _bars([100.0] * 6)
        df["long_entry"] = [True] * 6
        df["short_entry"] = [True] * 6
        df["long_exit"] = [True] * 6
        df["short_exit"] = [False] * 6
        return df

    def test_aligned_masking(self):
        df = self._frame()
        above = pd.Series([True, True, False, False, False, True])
        below = pd.Series([False, False, True, True, False, False])
        out = rg.apply_trend_gate(df, above, below)
        self.assertEqual(out["long_entry"].tolist(),
                         [True, True, False, False, False, True])
        self.assertEqual(out["short_entry"].tolist(),
                         [False, False, True, True, False, False])
        self.assertTrue(out["long_exit"].all())  # exits untouched
        self.assertTrue(df["long_entry"].all())  # original untouched

    def test_anti_aligned_masking(self):
        df = self._frame()
        above = pd.Series([True] * 6)
        below = pd.Series([False] * 6)
        out = rg.apply_trend_gate(df, above, below, aligned=False)
        self.assertFalse(out["long_entry"].any())
        self.assertTrue(out["short_entry"].all())

    def test_mask_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            rg.apply_trend_gate(self._frame(), [True], [False] * 6)


class TestLabelsAndSplit(unittest.TestCase):
    def test_labels_use_signal_bar_and_side(self):
        bar_times = np.arange(10) * 3_600_000
        above = np.array([False] * 5 + [True] * 5)
        below = ~above
        trades = pd.DataFrame({
            "entry_t": [6 * 3_600_000, 6 * 3_600_000,
                        2 * 3_600_000, 2 * 3_600_000, 999],
            "side": ["long", "short", "short", "long", "long"],
        })
        labels = rg.entry_alignment_labels(trades, bar_times, above, below)
        self.assertEqual(labels.tolist(),
                         ["aligned", "anti", "aligned", "anti", "unknown"])

    def test_split_partitions(self):
        trades = pd.DataFrame({
            "regime": ["aligned", "aligned", "anti"],
            "net_pnl": [10.0, -4.0, 3.0],
            "gross_pnl": [11.0, -3.0, 4.0],
            "fees_usd": [1.0, 1.0, 1.0],
        })
        split = rg.alignment_split(trades)
        self.assertEqual(split["aligned"]["trades"], 2)
        self.assertAlmostEqual(split["aligned"]["net_pnl_usd"], 6.0)
        self.assertAlmostEqual(
            split["aligned"]["net_pnl_usd"] + split["anti"]["net_pnl_usd"], 9.0)
        self.assertNotIn("unknown", split)


class TestEvaluateGate(unittest.TestCase):
    def test_pass_and_fail_shapes(self):
        ungated = {"trades": 100, "net_pnl_usd": 1000.0, "expectancy_usd": 10.0}
        good = {"trades": 60, "net_pnl_usd": 700.0, "expectancy_usd": 11.67}
        self.assertTrue(rg.evaluate_gate(good, ungated)["passes"])
        thin = {"trades": 30, "net_pnl_usd": 700.0, "expectancy_usd": 23.3}
        self.assertFalse(rg.evaluate_gate(thin, ungated)["passes"])
        worse = {"trades": 60, "net_pnl_usd": 500.0, "expectancy_usd": 8.3}
        self.assertFalse(rg.evaluate_gate(worse, ungated)["passes"])


if __name__ == "__main__":
    unittest.main()
