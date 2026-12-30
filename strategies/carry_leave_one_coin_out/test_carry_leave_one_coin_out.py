"""Synthetic tests for carry_leave_one_coin_out. No cache, no network."""
import unittest
import numpy as np
from strategies.carry_leave_one_coin_out import leave_one_out as C
from strategies.carry_leave_one_coin_out import risk as R

class TestLoco(unittest.TestCase):
    def test_constant_funding_apr(self):
        # 1.25e-5/hr = 10.95%/yr gross; minus 2% drag, minus 9bp/0.797yr.
        rates = np.full((6976, 3), 1.25e-5)
        s = C.basket_stats(rates, 9.0)
        self.assertAlmostEqual(s["net_apr"], 0.1095 - 0.02 - 0.0009 / s["years"], places=6)
    def test_drop_weak_leg_helps(self):
        rates = np.column_stack([np.full(1000, 3e-5), np.full(1000, 3e-5),
                                 np.zeros(1000)])
        a = C.analyze(np.arange(1000), rates)
        h = a["baskets"]["maker_haircut"]
        self.assertGreater(h["drop_HYPE"]["net_apr"], h["full"]["net_apr"])
    def test_gate_fail_when_leg_carries(self):
        rates = np.column_stack([np.zeros(6976), np.zeros(6976),
                                 np.full(6976, 3e-5)])
        a = C.analyze(np.arange(6976), rates)
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("drop_HYPE", a["gate"]["failing_baskets"])
    def test_gate_pass_uniform(self):
        rates = np.full((6976, 3), 2e-5)
        self.assertTrue(C.analyze(np.arange(6976), rates)["gate"]["passes"])
    def test_singles_present(self):
        a = C.analyze(np.arange(10), np.full((10, 3), 1e-5))
        self.assertEqual(sorted(a["singles"]["taker"]), ["BTC", "ETH", "HYPE"])
    def test_window(self):
        self.assertEqual(R.END_MS - R.START_MS, 6976 * 3600000)
    def test_summary(self):
        a = C.analyze(np.arange(10), np.full((10, 3), 1e-5))
        self.assertEqual(len(C.summary_lines(a)), 1 + 3 * (4 + 3))
if __name__ == "__main__":
    unittest.main()
