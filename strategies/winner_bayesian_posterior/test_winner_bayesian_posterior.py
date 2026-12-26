"""Synthetic tests for winner_bayesian_posterior. No cache/network."""

import math
import unittest

import numpy as np
import pandas as pd

from strategies.winner_bayesian_posterior import risk as R
from strategies.winner_bayesian_posterior.bayesian_posterior import (
    analyze, norm_cdf, posterior)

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


class TestNormCdf(unittest.TestCase):
    def test_known_values(self):
        self.assertAlmostEqual(norm_cdf(0.0), 0.5)
        self.assertAlmostEqual(norm_cdf(1.959963984540054), 0.975,
                               places=9)
        self.assertAlmostEqual(norm_cdf(-1.6448536269514722), 0.05,
                               places=9)

    def test_symmetry_and_tails(self):
        self.assertAlmostEqual(norm_cdf(2.0) + norm_cdf(-2.0), 1.0)
        self.assertGreater(norm_cdf(6.0), 0.999999)
        self.assertLess(norm_cdf(-6.0), 1e-6)


class TestPosterior(unittest.TestCase):
    def test_known_value(self):
        # sigma=100, sum=2500 over n=100, n0=50, prior mean 0:
        # mean = 2500/150, sd = 100/sqrt(150).
        q = posterior(100.0, 2500.0, 100, n0=50)
        self.assertAlmostEqual(q["posterior_mean_usd"], 2500.0 / 150.0)
        self.assertAlmostEqual(q["posterior_sd_usd"],
                               100.0 / math.sqrt(150.0))
        self.assertAlmostEqual(q["prior_sd_usd"],
                               100.0 / math.sqrt(50.0))
        self.assertAlmostEqual(
            q["p_mu_positive"],
            norm_cdf((2500.0 / 150.0) / (100.0 / math.sqrt(150.0))))

    def test_no_data_recovers_prior(self):
        q = posterior(100.0, 0.0, 0, n0=50)
        self.assertEqual(q["posterior_mean_usd"], 0.0)
        self.assertAlmostEqual(q["posterior_sd_usd"], q["prior_sd_usd"])
        self.assertAlmostEqual(q["p_mu_positive"], 0.5)

    def test_stronger_prior_shrinks_toward_zero(self):
        ps = [posterior(100.0, 2500.0, 100, n0=n0)["p_mu_positive"]
              for n0 in (10, 50, 200)]
        self.assertTrue(ps[0] > ps[1] > ps[2], ps)
        means = [posterior(100.0, 2500.0, 100, n0=n0)
                 ["posterior_mean_usd"] for n0 in (10, 50, 200)]
        self.assertTrue(means[0] > means[1] > means[2] > 0, means)

    def test_negative_data_p_below_half(self):
        q = posterior(100.0, -1180.2206699729713, 16, n0=50)
        self.assertLess(q["posterior_mean_usd"], 0.0)
        self.assertLess(q["p_mu_positive"], 0.5)

    def test_bad_inputs_raise(self):
        with self.assertRaises(ValueError):
            posterior(0.0, 0.0, 10)
        with self.assertRaises(ValueError):
            posterior(100.0, 0.0, 10, n0=0)


class TestAnalyze(unittest.TestCase):
    def test_strong_book_passes_gate(self):
        rng = np.random.default_rng(3)
        x = rng.normal(80, 60, 200)
        a = analyze(frame(x.tolist()))
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertGreaterEqual(
            a["posterior_with_forward"]["p_mu_positive"],
            R.GATE_MIN_P_POSITIVE)
        self.assertEqual(
            set(a["prior_sensitivity_with_forward"]),
            {"10", "50", "200"})

    def test_weak_book_fails_gate(self):
        rng = np.random.default_rng(3)
        x = rng.normal(0, 60, 200)
        a = analyze(frame(x.tolist()))
        self.assertFalse(a["gate"]["passes"], a["gate"])
        self.assertLess(a["posterior_with_forward"]["p_mu_positive"],
                        R.GATE_MIN_P_POSITIVE)
        # Forward hole drags the posterior down vs in-sample only.
        self.assertLess(
            a["posterior_with_forward"]["posterior_mean_usd"],
            a["posterior_in_sample_only"]["posterior_mean_usd"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([500.0, 400.0] * 5))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_by_underlying_split(self):
        a = analyze(frame([100.0, -10.0, 50.0, -60.0] * 10,
                          underlying=["dow", "dow", "hammer", "hammer"] * 10))
        self.assertEqual(set(a["by_underlying"]), {"dow", "hammer"})
        self.assertEqual(a["by_underlying"]["dow"]["trades"], 20)


if __name__ == "__main__":
    unittest.main()
