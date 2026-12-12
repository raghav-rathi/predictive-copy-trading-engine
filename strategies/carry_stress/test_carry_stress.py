"""Unit tests for carry_stress. Synthetic only, no network.

Run: python3 -m unittest strategies.carry_stress.test_carry_stress
"""

import unittest

import numpy as np

from strategies.carry_stress import stress as st


class TestScenarioApr(unittest.TestCase):
    def test_known_path(self):
        # 8760h at 1e-5/h on $10k: gross $876 = 8.76% APR gross.
        r = np.full(8760, 1e-5)
        s = st.scenario_apr(r, years=1.0, drag_pct=2.0)
        self.assertAlmostEqual(s["gross_funding_usd"], 876.0)
        self.assertAlmostEqual(s["costs_usd"], 11.0)   # 11bp once
        self.assertAlmostEqual(s["drag_usd"], 200.0)
        self.assertAlmostEqual(s["net_apr_pct"], 6.65)

    def test_half_funding_and_drag5(self):
        r = np.full(8760, 1e-5)
        s = st.scenario_apr(0.5 * r, 1.0, drag_pct=5.0)
        self.assertAlmostEqual(s["net_usd"], 438.0 - 11.0 - 500.0)
        self.assertLess(s["net_apr_pct"], 0)

    def test_zero_funding_floor(self):
        s = st.scenario_apr(np.zeros(100), 1.0, drag_pct=2.0)
        self.assertAlmostEqual(s["net_usd"], -211.0)

    def test_rotation_costs(self):
        r = np.full(8760, 1e-5)
        base = st.scenario_apr(r, 1.0, 2.0)
        monthly = st.scenario_apr(r, 1.0, 2.0, extra_rt_count=12)
        self.assertAlmostEqual(base["net_usd"] - monthly["net_usd"], 132.0)
        taker = st.scenario_apr(r, 1.0, 2.0, extra_bp=11.0)
        self.assertAlmostEqual(base["net_usd"] - taker["net_usd"], 11.0)


class TestFlips(unittest.TestCase):
    def test_flip_positive_only(self):
        r = np.array([1e-5, -2e-5, 0.0, 3e-5])
        self.assertTrue(np.allclose(st.flip_positive_only(r),
                                    [-1e-5, -2e-5, 0.0, -3e-5]))

    def test_flip_best_window(self):
        r = np.concatenate([np.zeros(720), np.full(720, 1e-5), np.zeros(720)])
        flipped, i = st.flip_best_window(r)
        self.assertEqual(i, 720)
        self.assertAlmostEqual(flipped.sum(), -720e-5)
        short, j = st.flip_best_window(np.ones(10))
        self.assertIsNone(j)
        self.assertTrue(np.allclose(short, np.ones(10)))


class TestGate(unittest.TestCase):
    def _book(self, stressed, base):
        return {"funding_half_drag5_gate": {"net_apr_pct": stressed},
                "base_drag2": {"net_apr_pct": base}}

    def test_pass(self):
        self.assertTrue(st.evaluate_gate(self._book(0.1, 5.18))["passes"])

    def test_stressed_negative_fails(self):
        self.assertFalse(st.evaluate_gate(self._book(-0.1, 5.18))["passes"])

    def test_replication_miss_fails(self):
        self.assertFalse(st.evaluate_gate(self._book(1.0, 4.5))["passes"])


if __name__ == "__main__":
    unittest.main()
