"""Unit tests for winner_streak_runs. Synthetic only: no network,
no data/ cache.

Run from repo root:
    HOME=/tmp/empty python3 -m unittest discover \
        -s strategies/winner_streak_runs -t .
"""

import math
import unittest

import pandas as pd

from strategies.winner_streak_runs import risk as cfg
from strategies.winner_streak_runs import streak_runs as sr

# Alternating signs: maximal runs, strong negative dependence.
ALTERNATING = [10.0, -10.0] * 25
# Two blocks: minimal runs, strong positive dependence.
BLOCKED = [10.0] * 25 + [-10.0] * 25
# Roughly iid-looking mix.
MIXED = [5.0, -3.0, 8.0, 2.0, -6.0, -1.0, 4.0, -2.0, 7.0, -5.0,
         3.0, -4.0, 6.0, -7.0, 1.0, 9.0, -8.0, 2.0, -3.0, 5.0]


class TestRunsTest(unittest.TestCase):
    def test_alternating_has_many_runs_negative_z_sign(self):
        # More runs than expected -> z positive.
        r = sr.runs_test(ALTERNATING)
        self.assertEqual(r["runs"], 50)
        self.assertEqual(r["n_wins"], 25)
        self.assertAlmostEqual(r["expected_runs"], 26.0)
        self.assertGreater(r["z"], 1.96)
        self.assertLess(r["p_two_sided"], 0.05)

    def test_blocked_has_two_runs(self):
        r = sr.runs_test(BLOCKED)
        self.assertEqual(r["runs"], 2)
        self.assertLess(r["z"], -1.96)

    def test_known_small_case(self):
        # W L W W L: n1=3, n2=2, runs=4, mu=2*3*2/5+1=3.4,
        # var=12*(12-5)/(25*4)=0.84, z=0.6/sqrt(0.84).
        r = sr.runs_test([1.0, -1.0, 1.0, 1.0, -1.0])
        self.assertEqual(r["runs"], 4)
        self.assertAlmostEqual(r["expected_runs"], 3.4)
        self.assertAlmostEqual(r["z"], 0.6 / math.sqrt(0.84))
        self.assertFalse(r["degenerate"])

    def test_zero_pnl_counts_as_loss(self):
        r = sr.runs_test([5.0, 0.0, 5.0])
        self.assertEqual(r["n_wins"], 2)
        self.assertEqual(r["n_losses"], 1)
        self.assertEqual(r["runs"], 3)

    def test_degenerate_inputs(self):
        for pnls in ([], [5.0], [1.0, 2.0, 3.0], [-1.0, -2.0]):
            r = sr.runs_test(pnls)
            self.assertTrue(r["degenerate"])
            self.assertEqual(r["z"], 0.0)


class TestAutocorrAndStreaks(unittest.TestCase):
    def test_lag1_alternating_near_minus_one(self):
        self.assertAlmostEqual(sr.lag1_autocorr(ALTERNATING), -1.0,
                               places=6)

    def test_lag1_blocked_positive_and_degenerate_safe(self):
        self.assertGreater(sr.lag1_autocorr(BLOCKED), 0.8)
        self.assertEqual(sr.lag1_autocorr([1.0, 2.0]), 0.0)
        self.assertEqual(sr.lag1_autocorr([3.0] * 10), 0.0)

    def test_longest_streaks(self):
        s = sr.longest_streaks([1, 1, 1, -1, -1, 1, -1, -1, -1, -1, 1])
        self.assertEqual(s["longest_win_streak"], 3)
        self.assertEqual(s["longest_loss_streak"], 4)
        self.assertEqual(sr.longest_streaks([]),
                         {"longest_win_streak": 0,
                          "longest_loss_streak": 0})


class TestPermutationAndConditional(unittest.TestCase):
    def test_permutation_deterministic_and_sane(self):
        a = sr.streak_permutation(MIXED, n_permutations=500, seed=7)
        b = sr.streak_permutation(MIXED, n_permutations=500, seed=7)
        self.assertEqual(a, b)
        self.assertEqual(a["longest_win_streak"], 2)
        self.assertGreater(a["perm_mean_longest_win"], 1.0)
        self.assertTrue(0.0 < a["p_win_streak_ge_observed"] <= 1.0)
        self.assertTrue(0.0 < a["p_loss_streak_ge_observed"] <= 1.0)

    def test_extreme_streak_is_rare_under_permutation(self):
        # 20 wins then 20 losses: longest streak 20 almost never
        # arises from shuffling.
        s = sr.streak_permutation([1.0] * 20 + [-1.0] * 20,
                                  n_permutations=500, seed=7)
        self.assertEqual(s["longest_win_streak"], 20)
        self.assertLess(s["p_win_streak_ge_observed"], 0.05)
        self.assertLess(s["perm_p95_longest_win"], 20)

    def test_conditional_pnl(self):
        # Sequence W(+10) L(-4) W(+6) W(+2): after-win next trades
        # are -4, +2 (mean -1); after-loss next is +6.
        c = sr.conditional_pnl([10.0, -4.0, 6.0, 2.0])
        self.assertEqual(c["after_win_trades"], 2)
        self.assertAlmostEqual(c["after_win_mean_net_usd"], -1.0)
        self.assertAlmostEqual(c["after_win_win_rate"], 0.5)
        self.assertEqual(c["after_loss_trades"], 1)
        self.assertAlmostEqual(c["after_loss_mean_net_usd"], 6.0)
        self.assertEqual(sr.conditional_pnl([5.0])["after_win_trades"], 0)


class TestOrderingAndGate(unittest.TestCase):
    def test_order_by_exit_time(self):
        frame = pd.DataFrame({
            "exit_t": [30, 10, 20], "entry_t": [1, 2, 3],
            "underlying": ["hammer"] * 3, "coin": ["BTC"] * 3,
            "net_pnl": [3.0, 1.0, 2.0]})
        ordered = sr.order_trades(frame)
        self.assertEqual(list(ordered["net_pnl"]), [1.0, 2.0, 3.0])
        with self.assertRaises(ValueError):
            sr.order_trades(pd.DataFrame({"net_pnl": [1.0]}))

    def test_gate_passes_on_mixed_fails_on_dependence(self):
        mixed = sr.analyze(MIXED * 5, n_permutations=200, seed=7)
        gate = sr.evaluate_gate(mixed)
        self.assertEqual(gate["passes"],
                         gate["runs_ok"] and gate["lag1_ok"])
        for dependent in (ALTERNATING, BLOCKED):
            g = sr.evaluate_gate(sr.analyze(dependent,
                                            n_permutations=200, seed=7))
            self.assertFalse(g["passes"])
        # Empty fails closed.
        self.assertFalse(sr.evaluate_gate(
            sr.analyze([], n_permutations=10))["passes"])


class TestRiskConstants(unittest.TestCase):
    def test_window_permutations_and_costs(self):
        self.assertEqual(cfg.START_MS, 1773525600000)
        self.assertEqual(cfg.END_MS, 1797170400000)
        self.assertEqual(cfg.N_PERMUTATIONS, 2000)
        for haircut, taker in ((cfg.RISK_DOWE_HAIRCUT, cfg.RISK_DOWE_TAKER),
                               (cfg.RISK_HAMMER_HAIRCUT, cfg.RISK_HAMMER_TAKER)):
            self.assertAlmostEqual(
                2 * (haircut.fee_rate + haircut.slippage_rate), 0.0009)
            self.assertAlmostEqual(
                2 * (taker.fee_rate + taker.slippage_rate), 0.0011)


if __name__ == "__main__":
    unittest.main()
