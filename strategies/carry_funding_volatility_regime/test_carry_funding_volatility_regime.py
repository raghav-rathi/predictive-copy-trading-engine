"""Synthetic tests for carry_funding_volatility_regime. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_volatility_regime.volatility_regime import (
    apr_pct, daily_samples, quintile_stats)

H = 3_600_000
T0 = 1773525600000


def hourly(n):
    return T0 + np.arange(n, dtype=np.int64) * H


class TestApr(unittest.TestCase):
    def test_annualisation(self):
        # 0.01%/h -> 87.6% APR
        self.assertAlmostEqual(apr_pct(0.0001), 87.6)


class TestDailySamples(unittest.TestCase):
    def test_causal_windows_and_step(self):
        # Trailing week flat at 1e-5, forward week flat at 3e-5:
        # std 0, trailing APR from first week only, forward from second.
        x = np.concatenate([np.full(168, 1e-5), np.full(168, 3e-5)])
        s = daily_samples(hourly(len(x)), x)
        self.assertEqual(len(s["index"]), 1)
        self.assertEqual(s["index"][0], 168)
        self.assertAlmostEqual(s["trailing_std"][0], 0.0)
        self.assertAlmostEqual(s["trailing_apr_pct"][0], apr_pct(1e-5))
        self.assertAlmostEqual(s["forward_apr_pct"][0], apr_pct(3e-5))

    def test_daily_step_count(self):
        x = np.full(168 + 168 + 48, 1e-5)
        s = daily_samples(hourly(len(x)), x)
        self.assertEqual(s["index"].tolist(), [168, 192, 216])

    def test_gap_skips_sample(self):
        x = np.full(168 + 168, 1e-5)
        t = hourly(len(x))
        t[200:] += H  # one-hour hole inside the forward window
        s = daily_samples(t, x)
        self.assertEqual(len(s["index"]), 0)

    def test_too_short(self):
        x = np.full(200, 1e-5)
        s = daily_samples(hourly(len(x)), x)
        self.assertEqual(len(s["index"]), 0)


class TestQuintileStats(unittest.TestCase):
    def _samples(self, std, fwd):
        std = np.asarray(std, float)
        return {"index": np.arange(len(std)),
                "trailing_std": std,
                "trailing_apr_pct": np.zeros(len(std)),
                "forward_apr_pct": np.asarray(fwd, float)}

    def test_spread_sign_and_size(self):
        # 10 samples: std rising, forward APR rising 0..9
        s = self._samples(np.arange(10) * 1e-5, np.arange(10.0))
        stats = quintile_stats(s)
        self.assertEqual([q["n"] for q in stats["quintiles"]],
                         [2, 2, 2, 2, 2])
        self.assertAlmostEqual(stats["quintiles"][0]["forward_apr_pct"], 0.5)
        self.assertAlmostEqual(stats["quintiles"][4]["forward_apr_pct"], 8.5)
        self.assertAlmostEqual(stats["q5_q1_spread_pp"], 8.0)

    def test_negative_spread(self):
        s = self._samples(np.arange(10) * 1e-5, np.arange(9.0, -1.0, -1.0))
        self.assertAlmostEqual(quintile_stats(s)["q5_q1_spread_pp"], -8.0)

    def test_uneven_split(self):
        s = self._samples(np.arange(12) * 1e-5, np.arange(12.0))
        stats = quintile_stats(s)
        self.assertEqual(sum(q["n"] for q in stats["quintiles"]), 12)

    def test_too_few(self):
        s = self._samples([1e-5, 2e-5], [1.0, 2.0])
        stats = quintile_stats(s)
        self.assertIsNone(stats["q5_q1_spread_pp"])
        self.assertEqual(stats["quintiles"], [])


if __name__ == "__main__":
    unittest.main()
