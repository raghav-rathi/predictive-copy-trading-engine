"""Synthetic tests for winner_ruin_probability. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_ruin_probability import risk as R
from strategies.winner_ruin_probability.ruin_probability import (
    analyze, bootstrap_ruin, path_max_drawdowns)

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


class TestPathMaxDrawdowns(unittest.TestCase):
    def test_known_paths(self):
        cum = np.array([[100.0, 50.0, 200.0, 20.0],   # peak 200 -> dd 180
                        [-10.0, -60.0, -30.0, -90.0],  # peak 0 -> dd 90
                        [10.0, 20.0, 30.0, 40.0]])     # monotone -> dd 0
        np.testing.assert_allclose(path_max_drawdowns(cum),
                                   [180.0, 90.0, 0.0])

    def test_empty(self):
        self.assertEqual(len(path_max_drawdowns(np.array([]))), 0)


class TestBootstrapRuin(unittest.TestCase):
    def test_constant_positive_never_ruined(self):
        b = bootstrap_ruin(np.array([10.0] * 50), n_paths=2000)
        for bk in b["bankrolls"].values():
            self.assertEqual(bk["ruin_probability"], 0.0)
        self.assertEqual(b["p_cum_positive_at_horizon"], 1.0)
        self.assertEqual(b["median_max_drawdown_usd"], 0.0)
        self.assertAlmostEqual(b["median_final_cum_usd"],
                               10.0 * R.HORIZON_TRADES)

    def test_constant_negative_always_ruined(self):
        # -$10/trade x 500 = -$5,000: ruins $2k and $5k (<= -5000
        # exactly at horizon), not $10k.
        b = bootstrap_ruin(np.array([-10.0] * 50), n_paths=2000)
        self.assertEqual(b["bankrolls"]["2000"]["ruin_probability"], 1.0)
        self.assertEqual(b["bankrolls"]["5000"]["ruin_probability"], 1.0)
        self.assertEqual(b["bankrolls"]["10000"]["ruin_probability"], 0.0)
        self.assertEqual(b["p_cum_positive_at_horizon"], 0.0)
        self.assertAlmostEqual(b["median_max_drawdown_usd"], 5000.0)

    def test_ruin_monotone_in_bankroll_and_seeded(self):
        rng = np.random.default_rng(7)
        x = rng.normal(5.0, 150.0, 364)
        a = bootstrap_ruin(x, n_paths=5000)
        b = bootstrap_ruin(x, n_paths=5000)
        self.assertEqual(a, b)
        ps = [a["bankrolls"][k]["ruin_probability"]
              for k in ("2000", "5000", "10000")]
        self.assertTrue(ps[0] >= ps[1] >= ps[2], ps)
        self.assertGreaterEqual(a["q95_max_drawdown_usd"],
                                a["median_max_drawdown_usd"])

    def test_empty_and_bad_horizon(self):
        self.assertEqual(bootstrap_ruin(np.array([]))["paths"], 0)
        self.assertEqual(
            bootstrap_ruin(np.array([1.0]), horizon=0)["paths"], 0)


class TestAnalyze(unittest.TestCase):
    def test_strong_book_passes_gate(self):
        rng = np.random.default_rng(3)
        x = rng.normal(60, 80, 300)
        a = analyze(frame(x.tolist()))
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertLess(a["gate"]["ruin_probability_gate_bankroll"],
                        R.GATE_MAX_RUIN_PROB)

    def test_weak_book_fails_gate(self):
        rng = np.random.default_rng(3)
        x = rng.normal(-5, 200, 300)
        a = analyze(frame(x.tolist()))
        self.assertFalse(a["gate"]["passes"], a["gate"])
        self.assertGreaterEqual(
            a["gate"]["ruin_probability_gate_bankroll"],
            R.GATE_MAX_RUIN_PROB)

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([500.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_by_underlying_split(self):
        a = analyze(frame([100.0, -10.0, 50.0, -60.0] * 10,
                          underlying=["dow", "dow", "hammer", "hammer"] * 10))
        self.assertEqual(set(a["by_underlying"]), {"dow", "hammer"})
        self.assertEqual(a["by_underlying"]["dow"]["trades"], 20)


if __name__ == "__main__":
    unittest.main()
