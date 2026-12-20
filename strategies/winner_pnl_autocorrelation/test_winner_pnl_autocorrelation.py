"""Synthetic tests for winner_pnl_autocorrelation. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_pnl_autocorrelation.autocorr import (
    analyze, autocorr, sign_runs)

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


class TestAutocorr(unittest.TestCase):
    def test_alternating_strong_negative_lag1_fails_gate(self):
        a = analyze(frame([100.0, -100.0] * 30))
        self.assertLess(a["pooled"]["lags"]["1"]["rho"], -0.9)
        self.assertFalse(a["gate"]["passes"])

    def test_blocky_positive_autocorr(self):
        x = np.array([10.0] * 20 + [-10.0] * 20 + [10.0] * 20)
        self.assertGreater(autocorr(x, 1), 0.8)
        sr = sign_runs(x)
        self.assertEqual(sr["runs"], 3)
        self.assertLess(sr["z"], -3)

    def test_seeded_noise_passes_and_runs_near_expected(self):
        rng = np.random.default_rng(7)
        a = analyze(frame(list(rng.normal(0, 100, 400))))
        self.assertTrue(a["gate"]["passes"], a["pooled"]["lags"])
        self.assertGreater(a["pooled"]["sign_runs"]["p"], 0.01)

    def test_exit_order_sorting_and_split(self):
        pnls = [10.0, -5.0, 20.0, -5.0] * 15
        df = frame(pnls, ["day_of_week_effect", "hammer"] * 30)
        shuffled = df.sample(frac=1.0, random_state=1).reset_index(drop=True)
        a, b = analyze(df), analyze(shuffled)
        self.assertAlmostEqual(a["pooled"]["lags"]["1"]["rho"],
                               b["pooled"]["lags"]["1"]["rho"])
        self.assertEqual(a["by_underlying"]["hammer"]["trades"], 30)
        self.assertEqual(set(a["pooled"]["lags"]), {"1", "2", "3", "5", "10"})

    def test_too_few_fails_closed(self):
        a = analyze(frame([10.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])

    def test_empty_and_constant(self):
        self.assertFalse(analyze(frame([]))["gate"]["passes"])
        self.assertEqual(autocorr(np.ones(50), 1), 0.0)
        self.assertEqual(sign_runs(np.array([1.0, 2.0]))["runs"], 1)


if __name__ == "__main__":
    unittest.main()
