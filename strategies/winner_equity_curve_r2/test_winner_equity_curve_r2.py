"""Synthetic tests for winner_equity_curve_r2. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_equity_curve_r2.equity_curve_r2 import (
    analyze, curve_stats, ols)

H = 3_600_000
START = 1773525600000


def frame(pnls, underlying=None):
    n = len(pnls)
    df = pd.DataFrame({"net_pnl": pnls, "gross_pnl": pnls,
                       "fees_usd": [0.0] * n,
                       "entry_t": [START + i * H for i in range(n)],
                       "exit_t": [START + (i + 1) * H for i in range(n)],
                       "coin": ["BTC"] * n})
    if underlying:
        df["underlying"] = underlying
    return df


class TestOls(unittest.TestCase):
    def test_perfect_line(self):
        fit = ols(np.arange(1, 101, dtype=float) * 10.0)
        self.assertAlmostEqual(fit["slope"], 10.0)
        self.assertAlmostEqual(fit["r2"], 1.0)

    def test_flat_line_no_r2(self):
        fit = ols(np.full(50, 100.0))
        self.assertAlmostEqual(fit["slope"], 0.0)
        self.assertIsNone(fit["r2"])

    def test_too_short(self):
        self.assertIsNone(ols(np.array([1.0, 2.0]))["r2"])

    def test_noisy_steady_beats_lucky_cluster_k(self):
        rng = np.random.default_rng(5)
        steady = np.cumsum(rng.normal(30, 40, 300))
        lucky = np.concatenate([np.zeros(290),
                                np.cumsum(np.full(10, 900.0))])
        self.assertGreater(ols(steady)["k_ratio"], ols(lucky)["k_ratio"])
        self.assertGreater(ols(steady)["r2"], ols(lucky)["r2"])


class TestAnalyze(unittest.TestCase):
    def test_steady_book_passes(self):
        rng = np.random.default_rng(11)
        a = analyze(frame(rng.normal(40, 35, 300).tolist()))
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_one_big_win_fails(self):
        pnls = [-20.0] * 200 + [20000.0]
        a = analyze(frame(pnls))
        self.assertFalse(a["gate"]["passes"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([100.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_order_by_exit_not_input(self):
        df = frame([100.0, -50.0, 100.0] * 20)
        shuffled = df.sample(frac=1.0, random_state=1)
        self.assertAlmostEqual(curve_stats(df)["r2"],
                               curve_stats(shuffled)["r2"])

    def test_by_underlying_split(self):
        a = analyze(frame([100.0, -10.0] * 20,
                          underlying=["dow", "hammer"] * 20))
        self.assertEqual(set(a["by_underlying"]), {"dow", "hammer"})


if __name__ == "__main__":
    unittest.main()
