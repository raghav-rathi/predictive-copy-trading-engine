"""Unit tests for carry_funding_autocorrelation (synthetic)."""
import unittest

import numpy as np

from strategies.carry_funding_autocorrelation import risk as R
from strategies.carry_funding_autocorrelation.autocorrelation import (
    analyze, audit_series)

H = R.HOUR_MS
N = int((R.WINDOW_END_MS - R.WINDOW_START_MS) / H)


def _series(rates, start=R.WINDOW_START_MS):
    rates = np.asarray(rates, dtype=float)
    t = start + np.arange(len(rates), dtype=np.int64) * H
    return t, rates


def _ar1(n=N, phi=0.98, mean=1e-5, seed=7):
    rng = np.random.default_rng(seed)
    x = np.empty(n)
    x[0] = mean
    shocks = rng.normal(0, 2e-6, n)
    for i in range(1, n):
        x[i] = mean + phi * (x[i - 1] - mean) + shocks[i]
    return x


class TestAutocorrelation(unittest.TestCase):
    def test_persistent_series_passes(self):
        a = analyze({c: _series(_ar1(seed=s))
                     for c, s in zip(R.COINS, (1, 2, 3))})
        self.assertTrue(a["gate"]["passes"])
        for c in R.COINS:
            self.assertGreater(
                a["per_coin"][c]["autocorrelation"]["lag_24h"]
                ["autocorrelation"], 0.3)
            self.assertGreater(a["per_coin"][c]["sign_persistence_24h"], 0.6)

    def test_white_noise_fails_autocorrelation(self):
        rng = np.random.default_rng(11)
        series = {c: _series(rng.normal(1e-5, 5e-6, N)) for c in R.COINS}
        a = analyze(series)
        self.assertFalse(a["gate"]["autocorrelation_ok"])
        self.assertFalse(a["gate"]["passes"])

    def test_mean_apr_and_positive_share(self):
        rates = np.where(np.arange(N) % 4 == 0, -1e-5, 1e-5)
        m = audit_series("BTC", *_series(rates))
        # mean = 0.5e-5/h -> 4.38% APR; 75% positive hours.
        self.assertAlmostEqual(m["mean_funding_apr_pct"], 4.38, places=2)
        self.assertAlmostEqual(m["positive_share"], 0.75, places=3)

    def test_sign_persistence_exact(self):
        # 48h blocks: + for 48h, - for 48h. At lag 24, half the
        # positive base cases sit in the first 24h of a block
        # (still + at +24) and half in the second (flip to -).
        rates = np.where((np.arange(N) // 48) % 2 == 0, 1e-5, -1e-5)
        m = audit_series("BTC", *_series(rates))
        self.assertAlmostEqual(m["sign_persistence_24h"], 0.5, places=2)

    def test_window_binding_excludes_pre_window(self):
        t, r = _series(np.full(N + 100, 1e-5),
                       start=R.WINDOW_START_MS - 100 * H)
        r[:100] = 1.0  # absurd pre-window funding, excluded
        m = audit_series("BTC", t, r)
        self.assertEqual(m["hours_in_window"], N)
        self.assertAlmostEqual(m["mean_funding_apr_pct"], 8.76, places=2)

    def test_gap_breaks_pairs_not_shortens_lag(self):
        t, r = _series(_ar1())
        keep = np.ones(N, dtype=bool)
        keep[1000:1100] = False  # 100h hole
        m = audit_series("BTC", t[keep], r[keep])
        self.assertEqual(m["hours_in_window"], N - 100)
        # lag-24 pairs lose the hole plus 24h on each side of it.
        self.assertEqual(
            m["autocorrelation"]["lag_24h"]["pairs"], N - 24 - 124)

    def test_constant_series_autocorrelation_none(self):
        m = audit_series("BTC", *_series(np.full(N, 1e-5)))
        self.assertIsNone(
            m["autocorrelation"]["lag_24h"]["autocorrelation"])
        self.assertAlmostEqual(m["sign_persistence_24h"], 1.0)

    def test_lag_structure_reported(self):
        m = audit_series("BTC", *_series(_ar1()))
        self.assertEqual(
            [m["autocorrelation"][f"lag_{lag}h"]["lag_h"]
             for lag in R.LAGS_H], list(R.LAGS_H))
        # AR(1) phi=0.98 decays with lag.
        ac = [m["autocorrelation"][f"lag_{lag}h"]["autocorrelation"]
              for lag in R.LAGS_H]
        self.assertGreater(ac[0], ac[-1])


if __name__ == "__main__":
    unittest.main()
