"""Synthetic tests for carry_deployment. No network, no data files."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np

from strategies.carry_deployment import deployment as D
from strategies.carry_deployment import risk as R

H = R.HOUR_MS


def series(rates, start=0):
    return np.arange(start, start + len(rates) * H, H, dtype=np.int64), \
        np.asarray(rates, dtype=float)


class TestAuditSeries(unittest.TestCase):
    def audit(self, rates):
        t, r = series(rates)
        return D.audit_series("X", t, r, window_start_ms=0,
                              window_end_ms=len(rates) * H)

    def test_constant_funding_apr_and_costs(self):
        # 8760h at 1e-5/hr = 8.76% gross APR on $10k = $876.
        a = self.audit([1e-5] * 8760)
        self.assertAlmostEqual(a["gross_funding_usd"], 876.0, places=6)
        self.assertAlmostEqual(a["gross_apr_pct"], 8.76, places=6)
        self.assertAlmostEqual(a["round_trip_cost_usd"], 11.0, places=9)
        self.assertAlmostEqual(a["round_trip_apr_drag_pct"], 0.11, places=9)
        # drag 2%: 876 - 11 - 200 = 665 -> 6.65% APR.
        self.assertAlmostEqual(a["scenarios"]["drag_2pct"]["net_usd"], 665.0, places=6)
        self.assertAlmostEqual(a["scenarios"]["drag_2pct"]["net_apr_pct"], 6.65, places=6)
        self.assertAlmostEqual(a["scenarios"]["drag_5pct"]["net_apr_pct"], 3.65, places=6)
        self.assertEqual(a["positive_share"], 1.0)
        self.assertEqual(a["negative_episodes"]["longest_hours"], 0)

    def test_window_filter(self):
        t, r = series([1e-5] * 100)
        a = D.audit_series("X", t, r, window_start_ms=10 * H,
                           window_end_ms=20 * H)
        self.assertEqual(a["hours_in_window"], 10)
        self.assertAlmostEqual(a["gross_funding_usd"], 1.0, places=9)

    def test_worst_rolling_and_streak(self):
        rates = [1e-5] * 720 + [-2e-5] * 720
        a = self.audit(rates)
        w30 = a["worst_rolling"]["30d"]
        self.assertAlmostEqual(w30["funding_pct_of_notional"], -1.44, places=9)
        # net after 2% drag pro-rated 720h: -1.44 - 2*720/8760.
        self.assertAlmostEqual(w30["net_after_gate_drag_pct"],
                               -1.44 - 2 * 720 / 8760, places=9)
        neg = a["negative_episodes"]
        self.assertEqual(neg["longest_hours"], 720)
        self.assertAlmostEqual(neg["cum_funding_pct_of_notional"], -1.44, places=9)
        self.assertAlmostEqual(a["worst_rolling"]["7d"]["funding_usd"],
                               -10000 * 2e-5 * 168, places=9)

    def test_streak_broken_by_gap(self):
        t = np.array([0, H, 3 * H, 4 * H], dtype=np.int64)  # gap at 2H
        neg = D.negative_streaks(t, np.array([-1e-5] * 4))
        self.assertEqual(neg["longest_hours"], 2)

    def test_basis_and_leverage(self):
        a = self.audit([1e-5] * 8760)
        b = a["basis_stress"]["shock_2pct"]
        self.assertEqual(b["pnl_if_perp_richens_usd"], -200.0)
        self.assertEqual(b["pnl_if_perp_cheapens_usd"], 200.0)
        self.assertAlmostEqual(b["years_of_gate_net_carry_to_recover"],
                               200.0 / 665.0, places=9)
        lev1, lev2 = a["leverage"]["lev_1x"], a["leverage"]["lev_2x"]
        self.assertEqual(lev1["perp_margin_usd"], 10000.0)
        self.assertEqual(lev1["adverse_move_to_exhaust_margin_pct"], 100.0)
        self.assertEqual(lev2["perp_margin_usd"], 5000.0)
        self.assertEqual(lev2["adverse_move_to_exhaust_margin_pct"], 50.0)
        # APR on total capital: 665 / 20000 (1x), 665 / 15000 (2x).
        self.assertAlmostEqual(lev1["gate_net_apr_on_total_capital_pct"], 3.325, places=9)
        self.assertAlmostEqual(lev2["gate_net_apr_on_total_capital_pct"],
                               665.0 / 15000 * 100, places=9)


class TestGate(unittest.TestCase):
    def _basket(self, rates):
        t, r = series(rates)
        return D.audit_series("B", t, r, window_start_ms=0,
                              window_end_ms=len(rates) * H)

    def test_pass(self):
        # 8.76% gross, 6.65% net@2%, worst30d net = 0.72-0.164 > -1.
        g = D.evaluate_gate(self._basket([1e-5] * 8760))
        self.assertTrue(g["passes"])

    def test_fail_on_apr(self):
        g = D.evaluate_gate(self._basket([5e-6] * 8760))  # net@2% ~2.27%
        self.assertFalse(g["basket_net_apr_gt_4p5"])
        self.assertFalse(g["passes"])

    def test_fail_on_worst30d_despite_apr(self):
        # Rich year but one brutal month: worst30d net << -1%.
        rates = [2e-5] * (8760 - 720) + [-5e-5] * 720
        g = D.evaluate_gate(self._basket(rates))
        self.assertTrue(g["basket_net_apr_gt_4p5"])
        self.assertFalse(g["worst_30d_net_gt_minus_1pct"])
        self.assertFalse(g["passes"])


if __name__ == "__main__":
    unittest.main()
