"""Unit tests for winner_correlation_gate. Synthetic only.

Run: python3 -m unittest discover -s strategies/winner_correlation_gate -t .
"""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_correlation_gate import regime as rg


def _frames(n=600, seed=3, correlated=True):
    rng = np.random.default_rng(seed)
    common = rng.normal(0, 0.01, n)
    frames = {}
    for i, coin in enumerate(rg.COINS):
        shock = common if correlated else rng.normal(0, 0.01, n)
        rets = shock + rng.normal(0, 0.002 if correlated else 0.0, n)
        close = 100.0 * np.exp(np.cumsum(rets))
        frames[coin] = pd.DataFrame({
            "t": np.arange(n) * 3_600_000, "o": close, "h": close,
            "l": close, "c": close, "v": np.ones(n)})
    return frames


class TestRho(unittest.TestCase):
    def test_log_returns_alignment_and_dropna(self):
        frames = _frames(50)
        frames["HYPE"] = frames["HYPE"].iloc[2:].reset_index(drop=True)
        rets = rg.log_returns(frames)
        self.assertEqual(list(rets.columns), rg.COINS)
        self.assertFalse(rets.isna().any().any())
        self.assertEqual(rets.index.min(), 3 * 3_600_000)  # HYPE's 1st return

    def test_correlated_coins_high_rho(self):
        rho = rg.mean_pairwise_rho(rg.log_returns(_frames()))
        self.assertGreater(rho.dropna().median(), 0.8)

    def test_independent_coins_low_rho(self):
        rho = rg.mean_pairwise_rho(rg.log_returns(_frames(correlated=False)))
        self.assertLess(abs(rho.dropna().median()), 0.3)

    def test_rho_warmup_nan(self):
        rho = rg.mean_pairwise_rho(rg.log_returns(_frames()))
        self.assertTrue(rho.iloc[:167].isna().all())
        self.assertFalse(np.isnan(rho.iloc[167]))

    def test_rho_causal_prefix(self):
        frames = _frames()
        full = rg.mean_pairwise_rho(rg.log_returns(frames))
        prefix_frames = {c: df.iloc[:400].copy() for c, df in frames.items()}
        prefix = rg.mean_pairwise_rho(rg.log_returns(prefix_frames))
        pd.testing.assert_series_equal(prefix, full.iloc[:len(prefix)])


class TestGateMask(unittest.TestCase):
    def test_warmup_vetoed(self):
        _, median, keep = rg.correlation_gate(_frames())
        self.assertFalse(keep.iloc[:335].any())  # shifted rho + 168 median obs
        self.assertTrue(median.iloc[335:].notna().all())

    def test_keep_is_shifted_rho_below_median(self):
        rho, median, keep = rg.correlation_gate(_frames())
        expected = (rho < median).fillna(False)
        pd.testing.assert_series_equal(keep, expected)
        # Shift: rho at t equals unshifted rho at t-1.
        unshifted = rg.mean_pairwise_rho(rg.log_returns(_frames()))
        np.testing.assert_allclose(rho.iloc[1:].to_numpy(float),
                                   unshifted.iloc[:-1].to_numpy(float),
                                   equal_nan=True)

    def test_mask_for_times_missing_vetoes(self):
        keep = pd.Series([True, False], index=[0, 3_600_000])
        mask = rg.mask_for_times(keep, [0, 3_600_000, 7_200_000])
        self.assertEqual(mask.tolist(), [True, False, False])

    def test_rho_distribution(self):
        dist = rg.rho_distribution(pd.Series([0.0, 0.5, 1.0, np.nan]))
        self.assertEqual(dist["n"], 3)
        self.assertAlmostEqual(dist["median"], 0.5)
        self.assertAlmostEqual(dist["frac_above_0p5"], 1 / 3)


class TestGateMechanics(unittest.TestCase):
    def _frame(self):
        df = _frames(6)["BTC"].copy()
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
        self.assertTrue(out["long_exit"].all())
        self.assertTrue(df["long_entry"].all())

    def test_labels_and_split(self):
        bar_times = np.arange(10) * 3_600_000
        keep = np.array([True] * 5 + [False] * 5)
        trades = pd.DataFrame({"entry_t": [3 * 3_600_000, 8 * 3_600_000, 999]})
        self.assertEqual(
            rg.entry_regime_labels(trades, bar_times, keep).tolist(),
            ["allowed", "vetoed", "unknown"])
        split_trades = pd.DataFrame({
            "regime": ["allowed", "vetoed"],
            "net_pnl": [10.0, 3.0], "gross_pnl": [11.0, 4.0],
            "fees_usd": [1.0, 1.0]})
        split = rg.regime_split(split_trades)
        self.assertAlmostEqual(
            split["allowed"]["net_pnl_usd"] + split["vetoed"]["net_pnl_usd"], 13.0)


class TestEvaluateGate(unittest.TestCase):
    def test_pass_and_fail_shapes(self):
        ungated = {"trades": 100, "net_pnl_usd": 1000.0, "expectancy_usd": 10.0}
        good = {"trades": 60, "net_pnl_usd": 700.0, "expectancy_usd": 11.67}
        self.assertTrue(rg.evaluate_gate(good, ungated)["passes"])
        worse = {"trades": 60, "net_pnl_usd": 600.0, "expectancy_usd": 10.0}
        self.assertFalse(rg.evaluate_gate(worse, ungated)["passes"])
        thin = {"trades": 20, "net_pnl_usd": 400.0, "expectancy_usd": 20.0}
        self.assertFalse(rg.evaluate_gate(thin, ungated)["passes"])

    def test_nonpositive_ungated_fails_closed(self):
        ungated = {"trades": 100, "net_pnl_usd": 0.0, "expectancy_usd": 0.0}
        gated = {"trades": 50, "net_pnl_usd": 100.0, "expectancy_usd": 2.0}
        self.assertFalse(rg.evaluate_gate(gated, ungated)["passes"])


if __name__ == "__main__":
    unittest.main()
