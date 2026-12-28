"""Synthetic tests for winner_conditional_expectancy_after_loss.
No cache/network."""

import unittest

import pandas as pd

from strategies.winner_conditional_expectancy_after_loss\
    .conditional_expectancy import (
        analyze, conditional_slices, order_trades, permutation_test,
        welch_t_test)

H = 3_600_000
START = 1773525600000


def frame(pnls, exit_offsets=None):
    n = len(pnls)
    exits = exit_offsets or list(range(1, n + 1))
    return pd.DataFrame({
        "net_pnl": pnls, "gross_pnl": pnls, "fees_usd": [0.0] * n,
        "entry_t": [START + (e - 1) * H for e in exits],
        "exit_t": [START + e * H for e in exits],
        "underlying": ["hammer"] * n, "coin": ["BTC"] * n,
        "side": ["long"] * n})


class TestSlices(unittest.TestCase):
    def test_after_win_and_loss(self):
        # seq: +100, -50, +200, -10 -> after win: -50, -10 (exp -30);
        # after loss: +200 (exp 200).
        s = conditional_slices([100.0, -50.0, 200.0, -10.0])
        self.assertEqual(s["after_win"]["n"], 2)
        self.assertAlmostEqual(s["after_win"]["expectancy_usd"], -30.0)
        self.assertAlmostEqual(s["after_win"]["win_rate"], 0.0)
        self.assertEqual(s["after_loss"]["n"], 1)
        self.assertAlmostEqual(s["after_loss"]["expectancy_usd"], 200.0)
        self.assertAlmostEqual(s["after_loss"]["win_rate"], 1.0)

    def test_two_consecutive(self):
        s = conditional_slices([-10.0, -20.0, 50.0, 60.0, -5.0])
        self.assertEqual(s["after_two_losses"]["n"], 1)
        self.assertAlmostEqual(
            s["after_two_losses"]["expectancy_usd"], 50.0)
        self.assertEqual(s["after_two_wins"]["n"], 1)
        self.assertAlmostEqual(
            s["after_two_wins"]["expectancy_usd"], -5.0)

    def test_worst_decile(self):
        # 20 trades: -1000, -900, then +10 x18. 10th percentile
        # interpolates between -900 and +10 (=-81), so the trades
        # after -1000 and -900 qualify: next = [-900, +10].
        s = conditional_slices([-1000.0, -900.0] + [10.0] * 18)
        self.assertAlmostEqual(s["worst_decile_threshold_usd"], -81.0)
        self.assertEqual(s["after_worst_decile"]["n"], 2)
        self.assertAlmostEqual(
            s["after_worst_decile"]["expectancy_usd"], -445.0)

    def test_zero_prev_is_neither(self):
        s = conditional_slices([0.0, 50.0, -50.0, 25.0])
        # prev sequence 0, +50, -50: after_win = [-50], after_loss=[25];
        # the trade after the zero-PnL prev is in neither slice.
        self.assertEqual(s["after_win"]["n"], 1)
        self.assertEqual(s["after_loss"]["n"], 1)

    def test_empty_and_single(self):
        for pnls in ([], [100.0]):
            s = conditional_slices(pnls)
            self.assertEqual(s["after_loss"]["n"], 0)
            self.assertIsNone(s["after_loss"]["expectancy_usd"])


class TestOrdering(unittest.TestCase):
    def test_sorts_by_exit_t(self):
        f = frame([1.0, 2.0, 3.0], exit_offsets=[3, 1, 2])
        self.assertEqual(list(order_trades(f)["net_pnl"]), [2.0, 3.0, 1.0])

    def test_tie_break_deterministic(self):
        f = frame([10.0, -10.0], exit_offsets=[5, 5])
        f.loc[0, "coin"] = "ETH"
        f.loc[1, "coin"] = "BTC"
        # same exit/entry/underlying: coin asc puts BTC (-10) first
        self.assertEqual(list(order_trades(f)["net_pnl"]), [-10.0, 10.0])


class TestWelch(unittest.TestCase):
    def test_known_value(self):
        # scipy reference: ttest_ind([1,2,3],[4,5], equal_var=False)
        # t=-3.273268353539886, p=0.049416256862577515, df=2.882...
        w = welch_t_test([1.0, 2.0, 3.0], [4.0, 5.0])
        self.assertAlmostEqual(w["diff_usd"], -2.5)
        self.assertAlmostEqual(w["t"], -3.273268353539886, places=9)
        self.assertAlmostEqual(w["p_value"], 0.049416256862577515,
                               places=9)
        self.assertAlmostEqual(w["df"], 2.8823529411764697, places=9)

    def test_identical_means_p_one(self):
        w = welch_t_test([1.0, 3.0], [2.0, 2.0])
        self.assertAlmostEqual(w["t"], 0.0)
        self.assertAlmostEqual(w["p_value"], 1.0)

    def test_too_small_none(self):
        self.assertIsNone(welch_t_test([1.0], [2.0, 3.0])["p_value"])


class TestPermutation(unittest.TestCase):
    def test_deterministic_seeded(self):
        a = permutation_test([10.0, 12.0, 9.0], [1.0, 2.0, 3.0],
                             n_permutations=2000, seed=7)
        b = permutation_test([10.0, 12.0, 9.0], [1.0, 2.0, 3.0],
                             n_permutations=2000, seed=7)
        self.assertEqual(a, b)
        self.assertLess(a["p_value"], 0.15)

    def test_identical_groups_p_one(self):
        p = permutation_test([5.0, 5.0], [5.0, 5.0],
                             n_permutations=500, seed=7)
        self.assertAlmostEqual(p["diff_usd"], 0.0)
        self.assertAlmostEqual(p["p_value"], 1.0)


class TestAnalyzeGate(unittest.TestCase):
    def test_positive_after_loss_passes(self):
        # alternating -50/+100: after-loss trades are all +100.
        a = analyze(frame([-50.0, 100.0] * 25),
                    n_permutations=1000, seed=7)
        self.assertGreaterEqual(a["slices"]["after_loss"]["n"], 30 - 6)
        self.assertAlmostEqual(
            a["slices"]["after_loss"]["expectancy_usd"], 100.0)
        # n after loss = 25 < 30 gate floor -> fails closed
        self.assertFalse(a["gate"]["passes"])
        a2 = analyze(frame([-50.0, 100.0] * 40),
                     n_permutations=1000, seed=7)
        self.assertTrue(a2["gate"]["passes"], a2["gate"])

    def test_negative_after_loss_fails(self):
        # all losses: after-loss expectancy is negative.
        a = analyze(frame([-200.0, -50.0] * 30),
                    n_permutations=1000, seed=7)
        self.assertLess(a["slices"]["after_loss"]["expectancy_usd"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_analyze_orders_trades(self):
        f = frame([100.0, -50.0] * 20, exit_offsets=list(range(40, 0, -1)))
        a = analyze(f, n_permutations=100, seed=7)
        self.assertEqual(a["trades"], 40)
        self.assertAlmostEqual(a["net_pnl_usd"], 1000.0)


if __name__ == "__main__":
    unittest.main()
