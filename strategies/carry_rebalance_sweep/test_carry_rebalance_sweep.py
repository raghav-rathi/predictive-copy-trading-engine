"""Synthetic-only tests for carry_rebalance_sweep (no cache/network).

Note: simulate() uses risk.LOOKBACK_H=168; synthetic series are
built around that constant rather than shrinking it.
"""

import unittest

import numpy as np

from strategies.carry_rebalance_sweep import rebalance as rb
from strategies.carry_rebalance_sweep import risk as R

H = R.LOOKBACK_H


def series(n, btc=0.0, eth=0.0, hype=0.0):
    t = R.WINDOW_START_MS + np.arange(n) * R.HOUR_MS
    rates = np.column_stack([np.full(n, btc), np.full(n, eth),
                             np.full(n, hype)])
    return t, rates


class TestNeverRotate(unittest.TestCase):
    def test_basket_is_mean(self):
        t, rates = series(10, btc=0.0003, eth=0.0, hype=-0.0003)
        sim = rb.simulate(t, rates, None)
        self.assertTrue(np.allclose(sim["hourly_rate"], 0.0))
        self.assertEqual(sim["rotations"], 0)
        self.assertEqual(sim["basket_hours_share"], 1.0)


class TestRotation(unittest.TestCase):
    def test_picks_highest_trailing_and_charges_two_thirds(self):
        # HYPE highest throughout; daily rotation after hour 168.
        t, rates = series(H + 48, btc=0.0001, eth=0.0002, hype=0.0003)
        sim = rb.simulate(t, rates, 24)
        self.assertEqual(sim["rotations"], 2)      # at H and H+24
        self.assertEqual(sim["switches"], 1)       # second: unchanged
        self.assertAlmostEqual(sim["rotated_fraction_sum"], 2 / 3)
        # Basket before H, HYPE rate from H on.
        self.assertAlmostEqual(sim["hourly_rate"][0], 0.0002)
        self.assertAlmostEqual(sim["hourly_rate"][H], 0.0003)
        self.assertAlmostEqual(sim["occupancy"]["HYPE"], 48 / (H + 48))

    def test_coin_to_coin_switch_charges_full(self):
        # BTC best in first lookback, then ETH funding explodes so
        # by the weekly decision ETH trailing mean wins.
        n = H + 168 + 10
        t, rates = series(n, btc=0.0002, eth=0.0, hype=0.0)
        rates[H:, 1] = 0.001  # ETH after first rotation
        sim = rb.simulate(t, rates, 168)
        self.assertEqual(sim["rotations"], 2)
        self.assertEqual(sim["switches"], 2)
        self.assertAlmostEqual(sim["rotated_fraction_sum"], 2 / 3 + 1.0)

    def test_no_lookahead(self):
        # Spike in the decision hour itself must not affect the pick:
        # trailing window is strictly before hour H.
        t, rates = series(H + 5, btc=0.0002, eth=0.0, hype=0.0)
        rates[H, 2] = 0.01
        sim = rb.simulate(t, rates, 24)
        self.assertAlmostEqual(sim["hourly_rate"][H], 0.0002)  # BTC held

    def test_tie_breaks_to_first_coin(self):
        t, rates = series(H + 5, btc=0.0001, eth=0.0001, hype=0.0001)
        sim = rb.simulate(t, rates, 24)
        self.assertGreater(sim["occupancy"]["BTC"], 0.0)
        self.assertEqual(sim["occupancy"]["ETH"], 0.0)

    def test_short_series_never_rotates(self):
        t, rates = series(100, hype=0.001)
        sim = rb.simulate(t, rates, 24)
        self.assertEqual(sim["rotations"], 0)
        self.assertEqual(sim["basket_hours_share"], 1.0)


class TestGate(unittest.TestCase):
    def _books(self, never, monthly, weekly, daily):
        return {k: {"scenarios": {"drag_2pct": {"net_apr_pct": v}}}
                for k, v in (("never", never), ("monthly", monthly),
                             ("weekly", weekly), ("daily", daily))}

    def test_pass_above_half_pp(self):
        g = rb.evaluate_gate(self._books(5.0, 5.4, 5.6, 5.2))
        self.assertEqual(g["best_frequency"], "weekly")
        self.assertTrue(g["passes"])

    def test_fail_at_or_below_half_pp(self):
        g = rb.evaluate_gate(self._books(5.0, 5.5, 5.49, 4.0))
        self.assertAlmostEqual(g["best_uplift_pp"], 0.5)
        self.assertFalse(g["passes"])  # strict >


class TestRiskConstants(unittest.TestCase):
    def test_window_and_costs(self):
        self.assertEqual(R.WINDOW_START_MS, 1773525600000)
        self.assertEqual(R.WINDOW_END_MS, 1797170400000)
        self.assertEqual(R.ROUND_TRIP_BP, 11.0)
        self.assertEqual(R.FREQUENCIES,
                         {"never": None, "monthly": 720,
                          "weekly": 168, "daily": 24})
        self.assertEqual(R.LOOKBACK_H, 168)

    def test_book_metrics_drag_math(self):
        # $1000 gross over 1y, no rotation: drag2 net = 1000-11-200.
        m = rb._book_metrics(np.full(8760, 1000.0 / 8760), 0.0, 1.0)
        self.assertAlmostEqual(m["gross_funding_usd"], 1000.0)
        self.assertAlmostEqual(
            m["scenarios"]["drag_2pct"]["net_usd"], 789.0)
        self.assertAlmostEqual(
            m["scenarios"]["drag_2pct"]["net_apr_pct"], 7.89)


if __name__ == "__main__":
    unittest.main()
