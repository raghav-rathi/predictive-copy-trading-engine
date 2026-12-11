"""Unit tests for risk_sizing_kelly. Synthetic only: no network, no data/ cache.

Run from repo root:
    python3 -m unittest discover -s strategies/risk_sizing_kelly -t .
"""

import unittest

import numpy as np

from strategies.risk_sizing_kelly import kelly as K


class TestKellyEstimators(unittest.TestCase):
    def test_mean_var_known_value(self):
        r = [0.02, -0.01, 0.02, -0.01]  # mean .005, var(ddof=1) .0003
        self.assertAlmostEqual(K.kelly_mean_var(r), 0.005 / 0.0003, places=6)

    def test_mean_var_empty_and_constant(self):
        self.assertEqual(K.kelly_mean_var([]), 0.0)
        self.assertEqual(K.kelly_mean_var([0.01, 0.01]), 0.0)

    def test_empirical_positive_edge_and_beats_neighbors(self):
        rng = np.random.default_rng(7)
        r = rng.normal(0.003, 0.02, size=500)
        f = K.kelly_empirical(r)
        self.assertGreater(f, 0.0)
        self.assertGreaterEqual(K.log_growth(r, f), K.log_growth(r, f * 0.5))
        self.assertGreaterEqual(K.log_growth(r, f), K.log_growth(r, min(f * 1.5, 0.999 / abs(r.min()))))

    def test_empirical_negative_edge_is_zero(self):
        self.assertEqual(K.kelly_empirical([-0.01, 0.005, -0.02, 0.001]), 0.0)
        self.assertEqual(K.kelly_empirical([]), 0.0)

    def test_empirical_never_certain_ruin(self):
        r = [0.05] * 20 + [-0.04]
        f = K.kelly_empirical(r)
        self.assertLess(f, 1.0 / 0.04)
        self.assertTrue(np.isfinite(K.log_growth(r, f)))

    def test_log_growth_ruinous_size(self):
        self.assertEqual(K.log_growth([0.01, -0.02], 100.0), float("-inf"))
        self.assertAlmostEqual(K.log_growth([0.0, 0.0], 5.0), 0.0)


class TestBootstrap(unittest.TestCase):
    def test_seeded_reproducible(self):
        r = [0.02, -0.015, 0.01, -0.005] * 25
        a = K.bootstrap(r, {"s": 1.0}, n_paths=500, seed=42)
        b = K.bootstrap(r, {"s": 1.0}, n_paths=500, seed=42)
        self.assertEqual(a, b)

    def test_all_wins_no_ruin_growth_above_one(self):
        out = K.bootstrap([0.01] * 50, {"s": 2.0}, n_paths=200, seed=1)["s"]
        self.assertEqual(out["ruin_prob_dd_gt_30pct"], 0.0)
        self.assertAlmostEqual(out["median_terminal_growth"], 1.02 ** 50, places=6)
        self.assertEqual(out["prob_terminal_below_start"], 0.0)

    def test_huge_size_ruins(self):
        r = [0.01, -0.02] * 50
        out = K.bootstrap(r, {"s": 20.0}, n_paths=500, seed=1)["s"]
        self.assertGreater(out["ruin_prob_dd_gt_30pct"], 0.9)

    def test_bigger_size_wider_spread(self):
        rng = np.random.default_rng(3)
        r = rng.normal(0.002, 0.02, size=200)
        out = K.bootstrap(r, {"small": 0.25, "big": 2.0}, n_paths=1000, seed=5)
        self.assertGreater(out["big"]["p95_max_dd"], out["small"]["p95_max_dd"])


class TestVolTargetAndGate(unittest.TestCase):
    def test_vol_target_math(self):
        r = [0.01, -0.01] * 50  # sd ~0.01005, 100 trades in 1 year
        vt = K.vol_target_size(r, window_years=1.0, target_ann_vol=0.10)
        self.assertAlmostEqual(vt["trades_per_year"], 100.0)
        self.assertAlmostEqual(
            vt["size_multiplier_for_target"] * vt["ann_vol_at_current_size"], 0.10)

    def test_gate_both_conditions(self):
        self.assertTrue(K.evaluate_gate(0.005, 2.0, 1.5)["passes"])
        self.assertFalse(K.evaluate_gate(0.01, 2.0, 1.5)["passes"])   # ruin not < 1%
        self.assertFalse(K.evaluate_gate(0.005, 1.5, 1.5)["passes"])  # growth not >
        self.assertFalse(K.evaluate_gate(0.05, 1.0, 1.5)["passes"])


if __name__ == "__main__":
    unittest.main()
