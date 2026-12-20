"""Synthetic tests for carry_funding_tail_events. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_tail_events.tail_events import analyze_series, tail_shares


class TestTailEvents(unittest.TestCase):
    def test_uniform_income_no_concentration(self):
        # 100 identical hours: top 5% of hours = 5% of income.
        a = analyze_series("X", np.full(100, 1e-4))
        self.assertAlmostEqual(
            a["tails"]["top_5pct"]["share_of_net"], 0.05)
        self.assertAlmostEqual(
            a["tails"]["top_1pct"]["share_of_net"], 0.01)
        self.assertAlmostEqual(a["positive_hour_share"], 1.0)

    def test_single_spike_dominates(self):
        r = np.zeros(100); r[0] = 1e-2; r[1:] = 1e-6
        s = tail_shares(r)
        # Top hour ~ 0.01 / (0.01 + 99e-6) ~ 99%.
        self.assertGreater(s["top_1pct"]["share_of_net"], 0.98)
        self.assertEqual(s["top_1pct"]["hours"], 1)

    def test_negative_tail_share(self):
        r = np.full(100, 2e-4); r[:5] = -2e-4
        s = tail_shares(r)
        # Net = 95*2e-4 - 5*2e-4 = 0.018; bottom5 = -0.001.
        self.assertAlmostEqual(
            s["bottom_5pct"]["share_of_net"], -0.001 / 0.018)
        self.assertAlmostEqual(
            s["top_5pct"]["share_of_gross_positive"], 5 / 95)

    def test_dollars(self):
        a = analyze_series("X", np.array([1e-4, -1e-4, 2e-4]))
        self.assertAlmostEqual(a["net_income_usd"], 2.0)
        self.assertAlmostEqual(a["gross_negative_usd"], -1.0)


if __name__ == "__main__":
    unittest.main()
