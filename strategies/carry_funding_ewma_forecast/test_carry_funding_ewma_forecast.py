"""Synthetic tests for carry_funding_ewma_forecast. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_ewma_forecast import risk as R
from strategies.carry_funding_ewma_forecast.ewma_forecast import (
    ewma_alpha, ewma_series, forecast_scores)

H = 3_600_000
START = 1773525600000


class TestEwma(unittest.TestCase):
    def test_alpha_halflife_24(self):
        self.assertAlmostEqual(ewma_alpha(24.0), 1 - 0.5 ** (1 / 24))

    def test_bad_halflife_raises(self):
        with self.assertRaises(ValueError):
            ewma_alpha(0.0)

    def test_seed_and_constant_series(self):
        out = ewma_series([3e-5] * 50)
        self.assertTrue(np.allclose(out, 3e-5))

    def test_halflife_decay(self):
        # One impulse then zeros: value halves after 24 more hours.
        x = [1.0] + [0.0] * 48
        out = ewma_series(x)
        self.assertAlmostEqual(out[24], 0.5, places=12)
        self.assertAlmostEqual(out[48], 0.25, places=12)

    def test_causal_future_does_not_change_past(self):
        a = ewma_series([1e-5, 2e-5, 3e-5, 4e-5])
        b = ewma_series([1e-5, 2e-5, 3e-5, 9e-3])
        self.assertTrue(np.allclose(a[:3], b[:3]))
        self.assertNotAlmostEqual(a[3], b[3])

    def test_empty(self):
        self.assertEqual(len(ewma_series([])), 0)


class TestForecastScores(unittest.TestCase):
    def test_constant_series_exact(self):
        s = forecast_scores(np.full(200, 2e-5))
        self.assertEqual(s["forecasts"], 200 - 47)
        self.assertAlmostEqual(s["realized_mean"], 2e-5)
        self.assertAlmostEqual(s["ewma"]["mae"], 0.0)
        self.assertAlmostEqual(s["naive"]["mae"], 0.0)
        self.assertAlmostEqual(s["constant_default"]["mae"],
                               abs(R.DEFAULT_RATE - 2e-5))
        self.assertAlmostEqual(s["constant_default"]["bias"],
                               R.DEFAULT_RATE - 2e-5)

    def test_too_short_no_forecasts(self):
        self.assertEqual(forecast_scores(np.full(47, 1e-5))["forecasts"], 0)
        self.assertEqual(forecast_scores(np.full(48, 1e-5))["forecasts"], 1)

    def test_gap_breaks_forecasts(self):
        n = 200
        t = START + H * np.arange(n)
        s_full = forecast_scores(np.full(n, 1e-5), t)
        t_gap = t.copy()
        t_gap[100:] += H  # one missing hour
        s_gap = forecast_scores(np.full(n, 1e-5), t_gap)
        self.assertLess(s_gap["forecasts"], s_full["forecasts"])

    def test_single_step_naive_adapts_fully_ewma_tails(self):
        # Long flat at 0, then flat at 4e-5: the trailing-24h
        # mean fully adapts within 24h, while the 24h-halflife
        # EWMA keeps a long tail — naive wins this synthetic.
        x = np.concatenate([np.zeros(500), np.full(500, 4e-5)])
        s = forecast_scores(x)
        self.assertGreater(s["ewma"]["mae"], 0)
        self.assertLess(s["naive"]["mae"], s["ewma"]["mae"])

    def test_rmse_ge_mae(self):
        rng = np.random.default_rng(7)
        s = forecast_scores(rng.normal(1e-5, 2e-5, 1000))
        for k in ("ewma", "naive", "constant_default"):
            self.assertGreaterEqual(s[k]["rmse"], s[k]["mae"])


if __name__ == "__main__":
    unittest.main()
