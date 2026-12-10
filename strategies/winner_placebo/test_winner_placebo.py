"""Unit tests for winner_placebo. Synthetic only: no network, no data/ cache.

Run from repo root:
    python3 -m unittest discover -s strategies/winner_placebo -t .
"""

import unittest
from types import SimpleNamespace

import numpy as np
import pandas as pd

from strategies.winner_placebo import placebo as pl


def _signal_frame(n=50):
    df = pd.DataFrame({c: np.zeros(n, dtype=bool) for c in pl.SIGNAL_COLS})
    df.loc[[5, 20], "long_entry"] = True
    df.loc[[7, 22], "long_exit"] = True
    df.loc[[10], "short_entry"] = True
    df.loc[[12], "short_exit"] = True
    return df


class TestSignFlip(unittest.TestCase):
    def test_all_positive_trades_small_p(self):
        s = pl.sign_flip_test([10.0] * 30, n_flips=2000, seed=1)
        self.assertEqual(s["n_trades"], 30)
        self.assertAlmostEqual(s["observed_mean_usd"], 10.0)
        self.assertLess(s["p_mean"], 0.01)

    def test_zero_trades_p_is_one(self):
        s = pl.sign_flip_test([0.0] * 20, n_flips=500, seed=1)
        self.assertEqual(s["p_mean"], 1.0)

    def test_empty_input(self):
        s = pl.sign_flip_test([], n_flips=100, seed=1)
        self.assertEqual(s["n_trades"], 0)
        self.assertEqual(s["p_mean"], 1.0)

    def test_pf_observed(self):
        s = pl.sign_flip_test([30.0, -10.0, -10.0], n_flips=500, seed=1)
        self.assertAlmostEqual(s["observed_pf"], 1.5)

    def test_seeded_reproducible(self):
        pnls = [5.0, -3.0, 8.0, -1.0, 2.0] * 4
        a = pl.sign_flip_test(pnls, n_flips=1000, seed=42)
        b = pl.sign_flip_test(pnls, n_flips=1000, seed=42)
        self.assertEqual(a, b)

    def test_symmetric_pnls_p_near_half(self):
        # Mean exactly 0: about half the flips are >= 0.
        s = pl.sign_flip_test([10.0, -10.0] * 25, n_flips=4000, seed=3)
        self.assertGreater(s["p_mean"], 0.4)
        self.assertLess(s["p_mean"], 0.65)


class TestShiftSignals(unittest.TestCase):
    def test_shift_moves_all_columns(self):
        out = pl.shift_signals(_signal_frame(), 24)
        self.assertEqual(np.flatnonzero(out["long_entry"]).tolist(), [29, 44])
        self.assertEqual(np.flatnonzero(out["long_exit"]).tolist(), [31, 46])
        self.assertEqual(np.flatnonzero(out["short_entry"]).tolist(), [34])
        self.assertEqual(np.flatnonzero(out["short_exit"]).tolist(), [36])

    def test_no_wraparound_edge_drops(self):
        out = pl.shift_signals(_signal_frame(30), 24)
        # long_entry at 20 -> 44 is past the end: dropped, not wrapped.
        self.assertEqual(np.flatnonzero(out["long_entry"]).tolist(), [29])
        self.assertFalse(out["long_entry"].iloc[:24].any())

    def test_zero_shift_identity(self):
        df = _signal_frame()
        out = pl.shift_signals(df, 0)
        for c in pl.SIGNAL_COLS:
            self.assertTrue((out[c] == df[c]).all())

    def test_negative_shift(self):
        out = pl.shift_signals(_signal_frame(), -5)
        self.assertEqual(np.flatnonzero(out["long_entry"]).tolist(), [0, 15])

    def test_output_bool_no_nan(self):
        out = pl.shift_signals(_signal_frame(), 7)
        for c in pl.SIGNAL_COLS:
            self.assertEqual(out[c].dtype, bool)
            self.assertFalse(out[c].isna().any())

    def test_original_unchanged(self):
        df = _signal_frame()
        pl.shift_signals(df, 10)
        self.assertEqual(np.flatnonzero(df["long_entry"]).tolist(), [5, 20])


class TestRandomShiftDraws(unittest.TestCase):
    def test_no_weekday_preserving_multiples(self):
        draws = pl.random_shift_draws(200, seed=pl.SHIFT_SEED)
        self.assertEqual(len(draws), 200)
        self.assertTrue(all(k % 168 != 0 for k in draws))
        self.assertTrue(all(1 <= k <= 336 for k in draws))

    def test_unique_and_seeded(self):
        a = pl.random_shift_draws(200, seed=9)
        b = pl.random_shift_draws(200, seed=9)
        self.assertEqual(a, b)
        self.assertEqual(len(set(a)), 200)

    def test_too_many_draws_rejected(self):
        with self.assertRaises(ValueError):
            pl.random_shift_draws(10_000, seed=1)


class TestDistributionSummary(unittest.TestCase):
    def test_rank_and_p95(self):
        s = pl.distribution_summary(list(range(100)), observed=99.0)
        self.assertEqual(s["percentile_rank"], 99.5)
        self.assertAlmostEqual(s["p95"], 94.05)
        self.assertAlmostEqual(s["empirical_p_ge"], 2 / 101)

    def test_observed_below_all(self):
        s = pl.distribution_summary([1.0, 2.0, 3.0], observed=-5.0)
        self.assertEqual(s["percentile_rank"], 0.0)
        self.assertEqual(s["empirical_p_ge"], 1.0)


class TestCombineAndGate(unittest.TestCase):
    def test_combine_pools_trades(self):
        def fake(nets):
            trades = pd.DataFrame({
                "net_pnl": nets,
                "gross_pnl": [x + 1.0 for x in nets],
                "fees_usd": [1.0] * len(nets),
            })
            return SimpleNamespace(trades=trades,
                                   equity=pd.Series([10_000.0, 10_100.0, 10_050.0]))
        m = pl.combine_results([(np.array([0, 1, 2]), fake([100.0, -50.0])),
                                (np.array([0, 1, 2]), fake([25.0]))])
        self.assertEqual(m["trades"], 3)
        self.assertAlmostEqual(m["net_pnl_usd"], 75.0)
        self.assertAlmostEqual(m["profit_factor"], 2.5)
        self.assertAlmostEqual(m["win_rate"], 2 / 3)

    def test_combine_zero_trades(self):
        empty = SimpleNamespace(
            trades=pd.DataFrame(columns=["net_pnl", "gross_pnl", "fees_usd"]),
            equity=pd.Series([10_000.0, 10_000.0]))
        m = pl.combine_results([(np.array([0, 1]), empty)])
        self.assertEqual(m["trades"], 0)
        self.assertEqual(m["net_pnl_usd"], 0.0)

    def test_gate_requires_both(self):
        self.assertTrue(pl.evaluate_gate(0.01, 100.0, 50.0)["passes"])
        self.assertFalse(pl.evaluate_gate(0.20, 100.0, 50.0)["passes"])
        self.assertFalse(pl.evaluate_gate(0.01, 40.0, 50.0)["passes"])
        self.assertFalse(pl.evaluate_gate(0.05, 100.0, 50.0)["passes"])


if __name__ == "__main__":
    unittest.main()
