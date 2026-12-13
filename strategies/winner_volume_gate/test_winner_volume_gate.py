"""Unit tests for winner_volume_gate. Synthetic only, no network.

Run: python3 -m unittest discover -s strategies/winner_volume_gate -t .
"""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_volume_gate import regime as rg


def _bars(volume):
    volume = np.asarray(volume, float)
    close = np.full(len(volume), 100.0)
    return pd.DataFrame({"t": np.arange(len(volume)) * 3_600_000,
                         "o": close, "h": close + 0.1, "l": close - 0.1,
                         "c": close, "v": volume})


class TestVolumeMask(unittest.TestCase):
    def test_trailing_mean_warmup_and_value(self):
        tr = rg.trailing_mean_volume(pd.Series(np.arange(1.0, 31.0)))
        self.assertTrue(tr.iloc[:23].isna().all())
        self.assertAlmostEqual(tr.iloc[23], np.arange(1.0, 25.0).mean())

    def test_warmup_bars_allowed_even_low_volume(self):
        mask = rg.volume_gate_mask(_bars(np.ones(400)))
        self.assertTrue(mask.iloc[:168].all())

    def test_constant_volume_vetoed_after_warmup(self):
        # trailing == expanding median -> strict > fails -> veto.
        mask = rg.volume_gate_mask(_bars(np.ones(400)))
        self.assertFalse(mask.iloc[168:].any())

    def test_volume_spike_allowed(self):
        v = np.ones(400)
        v[300:] = 10.0
        mask = rg.volume_gate_mask(_bars(v))
        self.assertTrue(mask.iloc[330])  # trailing well above median

    def test_volume_collapse_vetoed(self):
        v = np.full(400, 10.0)
        v[300:] = 0.1
        mask = rg.volume_gate_mask(_bars(v))
        self.assertFalse(mask.iloc[330])

    def test_mask_is_causal_prefix(self):
        rng = np.random.default_rng(7)
        df = _bars(rng.uniform(0.5, 2.0, 500))
        full = rg.volume_gate_mask(df)
        prefix = rg.volume_gate_mask(df.iloc[:300].copy())
        pd.testing.assert_series_equal(prefix, full.iloc[:300])

    def test_min_history_parameter(self):
        mask = rg.volume_gate_mask(_bars(np.ones(100)), min_history=10)
        self.assertTrue(mask.iloc[:10].all())
        self.assertFalse(mask.iloc[10:].any())


class TestGateMechanics(unittest.TestCase):
    def _frame(self):
        df = _bars([1.0] * 6)
        df["long_entry"] = [True] * 6
        df["short_entry"] = [True] * 6
        df["long_exit"] = [True] * 6
        df["short_exit"] = [False] * 6
        return df

    def test_apply_entry_gate_masks_entries_only(self):
        df = self._frame()
        out = rg.apply_entry_gate(df, [True, False, True, False, True, False])
        self.assertEqual(out["long_entry"].tolist(),
                         [True, False, True, False, True, False])
        self.assertEqual(out["short_entry"].tolist(),
                         [True, False, True, False, True, False])
        self.assertTrue(out["long_exit"].all())  # exits untouched
        self.assertTrue(df["long_entry"].all())  # original untouched

    def test_mask_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            rg.apply_entry_gate(self._frame(), [True])

    def test_labels_use_signal_bar(self):
        bar_times = np.arange(10) * 3_600_000
        keep = np.array([True] * 5 + [False] * 5)
        trades = pd.DataFrame({"entry_t": [3 * 3_600_000, 8 * 3_600_000, 999]})
        labels = rg.entry_regime_labels(trades, bar_times, keep)
        self.assertEqual(labels.tolist(), ["allowed", "vetoed", "unknown"])

    def test_split_partitions(self):
        trades = pd.DataFrame({
            "regime": ["allowed", "allowed", "vetoed"],
            "net_pnl": [10.0, -4.0, 3.0],
            "gross_pnl": [11.0, -3.0, 4.0],
            "fees_usd": [1.0, 1.0, 1.0],
        })
        split = rg.regime_split(trades)
        self.assertEqual(split["allowed"]["trades"], 2)
        self.assertAlmostEqual(
            split["allowed"]["net_pnl_usd"] + split["vetoed"]["net_pnl_usd"], 9.0)
        self.assertNotIn("unknown", split)


class TestEvaluateGate(unittest.TestCase):
    def test_pass_shape(self):
        ungated = {"trades": 100, "net_pnl_usd": 1000.0, "expectancy_usd": 10.0}
        good = {"trades": 60, "net_pnl_usd": 700.0, "expectancy_usd": 11.67}
        gate = rg.evaluate_gate(good, ungated)
        self.assertTrue(gate["passes"])
        self.assertAlmostEqual(gate["net_retention"], 0.7)

    def test_fail_on_expectancy_and_on_retention(self):
        ungated = {"trades": 100, "net_pnl_usd": 1000.0, "expectancy_usd": 10.0}
        worse = {"trades": 60, "net_pnl_usd": 600.0, "expectancy_usd": 10.0}
        self.assertFalse(rg.evaluate_gate(worse, ungated)["passes"])  # not >
        thin = {"trades": 20, "net_pnl_usd": 400.0, "expectancy_usd": 20.0}
        self.assertFalse(rg.evaluate_gate(thin, ungated)["passes"])  # <50% net

    def test_nonpositive_ungated_fails_closed(self):
        ungated = {"trades": 100, "net_pnl_usd": -5.0, "expectancy_usd": -0.05}
        gated = {"trades": 50, "net_pnl_usd": 100.0, "expectancy_usd": 2.0}
        self.assertFalse(rg.evaluate_gate(gated, ungated)["passes"])


if __name__ == "__main__":
    unittest.main()
