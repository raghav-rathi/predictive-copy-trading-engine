"""Synthetic tests for dow_hammer_lead_lag. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.dow_hammer_lead_lag.leadlag import analyze, cross_corr

DAY = 86_400_000


def frame(dow, ham):
    rows = ([("day_of_week_effect", i * DAY, v) for i, v in enumerate(dow)]
            + [("hammer", i * DAY, v) for i, v in enumerate(ham)])
    df = pd.DataFrame(rows, columns=["underlying", "exit_t", "net_pnl"])
    df["gross_pnl"] = df["net_pnl"] + 1.0
    df["fees_usd"] = 1.0
    return df


class TestLeadLag(unittest.TestCase):
    def test_independent_books_pass(self):
        rng = np.random.default_rng(7)
        a = analyze(frame(rng.normal(0, 100, 200), rng.normal(0, 100, 200)))
        self.assertTrue(a["gate"]["passes"])

    def test_identical_books_fail(self):
        x = list(np.random.default_rng(1).normal(0, 100, 100))
        a = analyze(frame(x, x))
        self.assertFalse(a["gate"]["passes"])
        self.assertAlmostEqual(a["gate"]["contemporaneous_rho"], 1.0, places=6)

    def test_lag_detection(self):
        rng = np.random.default_rng(3)
        x = rng.normal(0, 1, 100)
        y = np.concatenate([[0.0, 0.0], x[:-2]])
        self.assertGreater(cross_corr(x, y, 2), 0.95)

    def test_zero_variance_fails_closed(self):
        a = analyze(frame([0.0] * 50, [10.0] * 50))
        self.assertFalse(a["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
