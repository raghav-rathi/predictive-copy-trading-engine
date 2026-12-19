"""Synthetic tests for carry_funding_dispersion. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_dispersion.dispersion import (
    analyze_matrix, lag_autocorr)

H = 3_600_000


class TestDispersion(unittest.TestCase):
    def test_constant_rates(self):
        # BTC 1bp/hr, ETH 2bp/hr, HYPE 3bp/hr every hour.
        t = np.arange(48) * H
        m = np.tile([0.0001, 0.0002, 0.0003], (48, 1))
        a = analyze_matrix(("BTC", "ETH", "HYPE"), t, m)
        self.assertAlmostEqual(a["spread_bp_per_hr"]["mean"], 2.0)
        self.assertAlmostEqual(a["spread_apr_pp"]["mean"], 175.2)
        self.assertEqual(a["best_coin_share"]["HYPE"], 1.0)
        self.assertAlmostEqual(a["equal_weight_basket_apr_pct"], 175.2)
        self.assertAlmostEqual(a["always_best_coin_apr_pct"], 262.8)
        self.assertAlmostEqual(a["rotation_gain_upper_bound_pp"], 87.6)
        # Constant spread -> autocorr defined as 0, gate leg fails.
        self.assertEqual(a["spread_lag24_autocorr"], 0.0)

    def test_zero_dispersion_no_gain(self):
        t = np.arange(72) * H
        m = np.full((72, 3), 0.0001)
        a = analyze_matrix(("BTC", "ETH", "HYPE"), t, m)
        self.assertEqual(a["spread_bp_per_hr"]["mean"], 0.0)
        self.assertAlmostEqual(a["rotation_gain_upper_bound_pp"], 0.0)

    def test_daily_periodic_spread_autocorr_one(self):
        # Spread pattern repeats every 24h exactly.
        day = np.linspace(0.0, 0.0002, 24)
        spread = np.tile(day, 10)
        t = np.arange(len(spread)) * H
        self.assertAlmostEqual(lag_autocorr(t, spread, 24), 1.0, places=6)

    def test_autocorr_respects_time_gaps(self):
        # A missing day must not create false lag-24 pairs.
        t = np.concatenate([np.arange(24), np.arange(48, 72)]) * H
        x = np.concatenate([np.linspace(0, 1, 24), np.linspace(0, 1, 24)])
        self.assertEqual(lag_autocorr(t, x, 24), 0.0)


if __name__ == "__main__":
    unittest.main()
