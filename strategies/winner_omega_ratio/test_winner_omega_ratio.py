"""Synthetic tests for winner_omega_ratio. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_omega_ratio.omega_ratio import (
    analyze, gain_to_pain, omega, omega_stats, partial_moments)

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


class TestOmegaPrimitives(unittest.TestCase):
    def test_omega_zero_is_profit_factor(self):
        x = np.array([100.0, -50.0, 30.0, -20.0])
        self.assertAlmostEqual(omega(x, 0.0), 130.0 / 70.0)

    def test_partial_moments_known(self):
        up, down = partial_moments(np.array([10.0, -10.0]), 5.0)
        self.assertAlmostEqual(up, 2.5)
        self.assertAlmostEqual(down, 7.5)
        self.assertAlmostEqual(omega(np.array([10.0, -10.0]), 5.0), 1 / 3)

    def test_omega_decreases_in_threshold(self):
        rng = np.random.default_rng(7)
        x = rng.normal(20, 80, 500)
        vals = [omega(x, t) for t in (0.0, 5.0, 10.0, 20.0, 50.0)]
        self.assertTrue(all(a > b for a, b in zip(vals, vals[1:])))

    def test_no_downside_is_none(self):
        self.assertIsNone(omega(np.array([10.0, 20.0]), 0.0))
        self.assertIsNone(gain_to_pain(np.array([10.0])))

    def test_empty(self):
        self.assertEqual(partial_moments(np.array([]), 5.0), (0.0, 0.0))
        self.assertIsNone(omega(np.array([]), 0.0))

    def test_gain_to_pain(self):
        self.assertAlmostEqual(
            gain_to_pain(np.array([100.0, -40.0, -10.0])), 50.0 / 50.0)

    def test_symmetric_zero_mean_omega_one(self):
        x = np.array([50.0, -50.0] * 50)
        self.assertAlmostEqual(omega(x, 0.0), 1.0)


class TestAnalyze(unittest.TestCase):
    def test_strong_book_passes(self):
        rng = np.random.default_rng(3)
        x = rng.normal(60, 50, 200)
        a = analyze(frame(x.tolist()))
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_weak_book_fails(self):
        rng = np.random.default_rng(3)
        x = rng.normal(2, 90, 200)
        a = analyze(frame(x.tolist()))
        self.assertFalse(a["gate"]["passes"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([100.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_by_underlying_split(self):
        a = analyze(frame([100.0, -10.0, 50.0, -60.0] * 10,
                          underlying=["dow", "dow", "hammer", "hammer"] * 10))
        self.assertEqual(set(a["by_underlying"]), {"dow", "hammer"})
        self.assertEqual(a["by_underlying"]["dow"]["trades"], 20)

    def test_stats_keys(self):
        s = omega_stats(np.array([10.0, -5.0]))
        self.assertEqual(set(s["omega"]), {"0", "5", "10", "20"})


if __name__ == "__main__":
    unittest.main()
