"""Unit tests for volatility_regime_gate. Synthetic only: no
network, no data/ cache.

Run from repo root:
    python3 -m unittest discover -s strategies/volatility_regime_gate -t .
"""

import unittest

import numpy as np
import pandas as pd

from strategies.volatility_regime_gate import regime as rg


def _bars(n=200, vol_step=None):
    """Synthetic 1h bars around 100; vol_step=(bar, half_range)."""
    rng = np.random.default_rng(7)
    close = 100.0 + np.cumsum(rng.normal(0, 0.05, n))
    # Cycling half-range so ATR% crosses its expanding median both
    # ways (a constant range makes ATR% near-monotonic as the Wilder
    # EMA converges, which is a fixture artifact, not a regime).
    half = 0.10 * (1.0 + 0.6 * np.sin(np.arange(n) / 9.0))
    if vol_step is not None:
        half[vol_step[0]:] = vol_step[1]
    return pd.DataFrame({
        "t": np.arange(n) * 3_600_000,
        "o": close, "h": close + half, "l": close - half,
        "c": close, "v": np.ones(n),
    })


class TestAtrPctAndMedian(unittest.TestCase):
    def test_atr_pct_scale(self):
        df = _bars(100)
        pct = rg.atr_pct(df)
        # half-range 0.10 on ~100 => TR ~0.20 => ATR% ~0.2.
        self.assertTrue(pct.iloc[50:].between(0.05, 0.6).all())
        self.assertTrue(pct.iloc[:13].isna().all())

    def test_expanding_median_is_causal(self):
        s = pd.Series([1.0, 3.0, 2.0, 100.0, 4.0] * 10)
        med = rg.expanding_median(s, min_periods=1)
        # Prefix medians must not depend on later values.
        med_prefix = rg.expanding_median(s.iloc[:20], min_periods=1)
        pd.testing.assert_series_equal(med.iloc[:20], med_prefix)
        self.assertEqual(med.iloc[0], 1.0)
        self.assertEqual(med.iloc[1], 2.0)

    def test_low_vol_mask_warmup_false_and_bool(self):
        mask = rg.low_vol_mask(_bars(200))
        self.assertEqual(mask.dtype, bool)
        self.assertFalse(mask.iloc[:13].any())
        # Roughly half the classified bars are low by construction.
        frac = mask.iloc[14:].mean()
        self.assertTrue(0.3 < frac < 0.75)

    def test_vol_step_turns_high(self):
        # Quiet bars then a volatility explosion: late bars must
        # classify high (ATR% far above its expanding median).
        df = _bars(300, vol_step=(200, 3.0))
        mask = rg.low_vol_mask(df)
        self.assertFalse(mask.iloc[250:].any())


class TestEntryGate(unittest.TestCase):
    def _signal_frame(self, n=20):
        df = pd.DataFrame({c: np.zeros(n, dtype=bool)
                           for c in rg.SIGNAL_COLS})
        df.loc[[2, 5, 9], "long_entry"] = True
        df.loc[[3, 12], "short_entry"] = True
        df.loc[[6, 15], "long_exit"] = True
        df.loc[[14], "short_exit"] = True
        return df

    def test_masks_entries_not_exits(self):
        df = self._signal_frame()
        keep = np.zeros(20, dtype=bool)
        keep[[2, 3, 12]] = True
        out = rg.apply_entry_gate(df, keep)
        self.assertEqual(np.flatnonzero(out["long_entry"]).tolist(), [2])
        self.assertEqual(np.flatnonzero(out["short_entry"]).tolist(),
                         [3, 12])
        self.assertEqual(np.flatnonzero(out["long_exit"]).tolist(), [6, 15])
        self.assertEqual(np.flatnonzero(out["short_exit"]).tolist(), [14])

    def test_original_unchanged_and_len_checked(self):
        df = self._signal_frame()
        rg.apply_entry_gate(df, np.ones(20, dtype=bool))
        self.assertEqual(np.flatnonzero(df["long_entry"]).tolist(), [2, 5, 9])
        with self.assertRaises(ValueError):
            rg.apply_entry_gate(df, np.ones(5, dtype=bool))


class TestRegimeLabelsAndSplit(unittest.TestCase):
    def test_labels_read_signal_bar(self):
        bar_times = np.arange(10) * 3_600_000
        low = np.array([True, False, True, True, False,
                        False, True, False, True, True])
        trades = pd.DataFrame({
            # entry at bar 3 -> regime of bar 2 (low);
            # entry at bar 5 -> regime of bar 4 (high);
            # entry at bar 0 -> unknown; off-grid -> unknown.
            "entry_t": [bar_times[3], bar_times[5], bar_times[0], 999],
            "net_pnl": [10.0, -4.0, 1.0, 2.0],
            "gross_pnl": [12.0, -2.0, 3.0, 4.0],
            "fees_usd": [2.0] * 4,
        })
        labels = rg.entry_regime_labels(trades, bar_times, low)
        self.assertEqual(labels.tolist(),
                         ["low", "high", "unknown", "unknown"])
        trades["regime"] = labels.to_numpy()
        split = rg.regime_split(trades)
        self.assertAlmostEqual(split["low"]["net_pnl_usd"], 10.0)
        self.assertAlmostEqual(split["high"]["net_pnl_usd"], -4.0)
        total = sum(m["net_pnl_usd"] for m in split.values())
        self.assertAlmostEqual(total, trades["net_pnl"].sum())


class TestGate(unittest.TestCase):
    def _book(self, trades, net):
        return {"trades": trades, "net_pnl_usd": net,
                "expectancy_usd": net / trades if trades else 0.0}

    def test_pass_requires_all_three(self):
        ungated = self._book(100, 1000.0)
        self.assertTrue(rg.evaluate_gate(self._book(50, 600.0),
                                         ungated)["passes"])
        # Expectancy not better.
        self.assertFalse(rg.evaluate_gate(self._book(60, 600.0),
                                          ungated)["passes"])
        # Net retention < 50% despite better expectancy.
        self.assertFalse(rg.evaluate_gate(self._book(41, 450.0),
                                          ungated)["passes"])
        # Trade retention < 40% despite better expectancy/net.
        self.assertFalse(rg.evaluate_gate(self._book(39, 600.0),
                                          ungated)["passes"])

    def test_boundary_values_pass(self):
        ungated = self._book(100, 1000.0)
        # Exactly 50% net, 40% trades, expectancy 12.5 > 10.
        self.assertTrue(rg.evaluate_gate(self._book(40, 500.0),
                                         ungated)["passes"])

    def test_nonpositive_ungated_fails_closed(self):
        gate = rg.evaluate_gate(self._book(10, 100.0),
                                self._book(100, -50.0))
        self.assertFalse(gate["passes"])
        self.assertEqual(gate["net_retention"], 0.0)


if __name__ == "__main__":
    unittest.main()
