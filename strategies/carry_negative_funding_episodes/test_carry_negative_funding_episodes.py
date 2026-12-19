"""Synthetic tests for carry_negative_funding_episodes.

No cache/network.
"""

import unittest

import numpy as np

from strategies.carry_negative_funding_episodes.episodes import (
    analyze_series, episode_durations, worst_rolling_apr)

H = 3_600_000


class TestEpisodes(unittest.TestCase):
    def test_episode_durations_and_share(self):
        # Runs of 3 and 1 negative hours out of 10.
        r = np.array([1, -1, -2, -1, 1, 1, -3, 1, 1, 1], dtype=float) * 1e-4
        t = np.arange(len(r)) * H
        self.assertEqual(episode_durations(t, r), [3, 1])
        a = analyze_series("X", t, r)
        self.assertEqual(a["episode_count"], 2)
        self.assertAlmostEqual(a["negative_share"], 0.4)
        self.assertEqual(a["duration_hours"]["max"], 3)
        self.assertAlmostEqual(a["min_rate_bp_per_hr"], -3.0)

    def test_gap_breaks_episode(self):
        t = np.array([0, 1, 5, 6]) * H
        r = np.full(4, -1e-4)
        self.assertEqual(episode_durations(t, r), [2, 2])

    def test_no_negative_hours(self):
        t = np.arange(200) * H
        a = analyze_series("X", t, np.full(200, 1e-4))
        self.assertEqual(a["episode_count"], 0)
        self.assertEqual(a["negative_share"], 0.0)
        self.assertEqual(a["cumulative_negative_usd"], 0.0)
        self.assertAlmostEqual(a["worst_7d_rolling_apr_pct"], 87.6)

    def test_worst_rolling_week(self):
        # One bad week at -1bp/hr inside otherwise +1bp/hr.
        r = np.full(24 * 21, 1e-4)
        r[24 * 7:24 * 14] = -1e-4
        self.assertAlmostEqual(worst_rolling_apr(r), -87.6, places=4)
        a = analyze_series("X", np.arange(len(r)) * H, r)
        self.assertEqual(a["duration_hours"]["max"], 168)
        # Drag: -(168 * 1e-4) * $10k = -$168.
        self.assertAlmostEqual(a["cumulative_negative_usd"], -168.0)


if __name__ == "__main__":
    unittest.main()
