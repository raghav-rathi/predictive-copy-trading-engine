"""Synthetic tests for carry_funding_extreme_events. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_extreme_events.extreme_events import (
    apr_pct, cluster_share, extreme_indices, forward_apr, sign_stats)

H = 3_600_000
T0 = 1773525600000


def hourly(n):
    return T0 + np.arange(n, dtype=np.int64) * H


class TestExtremeIndices(unittest.TestCase):
    def test_strict_threshold(self):
        x = np.array([0.0001, 0.00010001, -0.0001, -0.0002, 0.0])
        self.assertEqual(extreme_indices(x, +1).tolist(), [1])
        self.assertEqual(extreme_indices(x, -1).tolist(), [3])

    def test_none(self):
        x = np.full(100, 1e-5)
        self.assertEqual(len(extreme_indices(x, +1)), 0)
        self.assertEqual(len(extreme_indices(x, -1)), 0)


class TestClusterShare(unittest.TestCase):
    def test_isolated_vs_clustered(self):
        t = hourly(200)
        # extremes at 0, 10 (clustered pair) and 100 (isolated)
        self.assertAlmostEqual(
            cluster_share(t, np.array([0, 10, 100])), 2 / 3)

    def test_exactly_24h_counts(self):
        t = hourly(100)
        self.assertAlmostEqual(
            cluster_share(t, np.array([0, 24])), 1.0)
        self.assertAlmostEqual(
            cluster_share(t, np.array([0, 25])), 0.0)

    def test_empty_and_single(self):
        t = hourly(10)
        self.assertIsNone(cluster_share(t, np.array([], dtype=int)))
        self.assertEqual(cluster_share(t, np.array([3])), 0.0)


class TestForwardApr(unittest.TestCase):
    def test_excludes_extreme_hour(self):
        # Extreme at 0 (2e-4), next 24h flat 1e-5, then junk.
        x = np.concatenate([[2e-4], np.full(24, 1e-5), np.full(50, 9e-4)])
        mean_apr, med_apr, used, excluded = forward_apr(x, [0], 24)
        self.assertAlmostEqual(mean_apr, apr_pct(1e-5))
        self.assertAlmostEqual(med_apr, apr_pct(1e-5))
        self.assertEqual((used, excluded), (1, 0))

    def test_incomplete_window_excluded(self):
        x = np.full(50, 2e-4)
        mean_apr, _, used, excluded = forward_apr(x, [40], 24)
        self.assertIsNone(mean_apr)
        self.assertEqual((used, excluded), (0, 1))

    def test_exact_fit_included(self):
        x = np.full(25, 1e-5)  # extreme at 0 + exactly 24 forward hours
        _, _, used, excluded = forward_apr(x, [0], 24)
        self.assertEqual((used, excluded), (1, 0))


class TestSignStats(unittest.TestCase):
    def test_persistent_extreme_retention(self):
        # One extreme hour at 2e-4, funding stays at 1.5e-4 after:
        # retention = 1.5/2.0 = 0.75 at both horizons.
        x = np.concatenate([[2e-4], np.full(100, 1.5e-4)])
        s = sign_stats(hourly(len(x)), x, +1)
        # Note: the 1.5e-4 hours are themselves extremes too.
        self.assertEqual(s["count"], 101)
        self.assertAlmostEqual(s["cluster_share_24h"], 1.0)

    def test_isolated_spike_snaps_back(self):
        x = np.full(200, 1e-5)
        x[10] = 2e-4
        s = sign_stats(hourly(len(x)), x, +1)
        self.assertEqual(s["count"], 1)
        self.assertEqual(s["cluster_share_24h"], 0.0)
        self.assertAlmostEqual(s["extreme_hour_apr_pct"], apr_pct(2e-4))
        self.assertAlmostEqual(s["forward_72h_apr_pct"], apr_pct(1e-5))
        self.assertAlmostEqual(s["retention_72h"], 0.05)

    def test_negative_sign(self):
        x = np.full(200, 1e-5)
        x[10] = -2e-4
        x[11:11 + 72] = -1e-4
        s = sign_stats(hourly(len(x)), x, -1)
        self.assertEqual(s["count"], 1)  # -1e-4 is not < -1e-4
        self.assertAlmostEqual(s["forward_72h_apr_pct"], apr_pct(-1e-4))
        self.assertAlmostEqual(s["retention_72h"], 0.5)

    def test_no_extremes(self):
        x = np.full(200, 1e-5)
        s = sign_stats(hourly(len(x)), x, +1)
        self.assertEqual(s["count"], 0)
        self.assertIsNone(s["extreme_hour_apr_pct"])
        self.assertIsNone(s["retention_72h"])


if __name__ == "__main__":
    unittest.main()
