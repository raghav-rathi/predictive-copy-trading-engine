"""Synthetic tests for carry_exit_rule_sweep.

No cache/network."""

import unittest

import numpy as np

from strategies.carry_exit_rule_sweep.exit_rule_sweep import (
    evaluate_gate, simulate_exit_rule, trailing_day_means)

NOTIONAL = 30_000.0
DAY = 24


def _days(*daily_rates):
    """Hourly basket rates from per-day constant rates."""
    return np.concatenate([np.full(DAY, r) for r in daily_rates])


class TestTrailingDayMeans(unittest.TestCase):
    def test_checkpoints_use_past_only(self):
        rates = _days(1e-5, -2e-5, 3e-5, 0.0)
        idx, means = trailing_day_means(rates)
        self.assertEqual(idx.tolist(), [24, 48, 72])
        self.assertTrue(np.allclose(means, [1e-5, -2e-5, 3e-5]))

    def test_too_short(self):
        idx, means = trailing_day_means(np.zeros(24))
        self.assertEqual((len(idx), len(means)), (0, 0))
        with self.assertRaises(ValueError):
            trailing_day_means(np.zeros(100), 0)


class TestSimulate(unittest.TestCase):
    def test_always_on_arithmetic(self):
        # 8760h at 1e-5/hr: gross 8.76%, drag 2%, one 9bp RT
        r = simulate_exit_rule(np.full(8760, 1e-5), None)
        self.assertAlmostEqual(r["gross_apr"], 0.0876)
        self.assertAlmostEqual(r["net_apr"], 0.0876 - 0.02 - 0.0009)
        self.assertEqual(r["time_in_market_frac"], 1.0)
        self.assertEqual(r["round_trips"], 0)
        self.assertAlmostEqual(r["cost_usd"], 0.0009 * NOTIONAL)

    def test_k1_exits_and_reenters(self):
        # day0 +, day1 -, day2 -, day3 +, day4 +
        # checkpoint 24: trailing day0 + -> stay
        # checkpoint 48: trailing day1 - -> exit (k=1)
        # checkpoint 72: trailing day2 - -> stay out
        # checkpoint 96: trailing day3 + -> re-enter
        rates = _days(1e-5, -1e-5, -1e-5, 1e-5, 1e-5)
        r = simulate_exit_rule(rates, 1)
        self.assertEqual(
            [(t["hour_idx"], t["type"]) for t in r["transitions"]],
            [(48, "exit"), (96, "reentry")])
        self.assertEqual(r["round_trips"], 1)
        self.assertEqual(r["hours_in_market"], 48 + 24)
        # funding: days 0,1 in (+1e-5,-1e-5 cancel), day4 in
        self.assertAlmostEqual(r["funding_usd"],
                               24 * 1e-5 * NOTIONAL)
        # costs: entry 4.5 + exit 4.5 + reentry 4.5 + final 4.5
        self.assertAlmostEqual(r["cost_usd"], 0.0018 * NOTIONAL)
        # drag only on 72 in-market hours
        self.assertAlmostEqual(r["drag_usd"],
                               0.02 * NOTIONAL * 72 / 8760)

    def test_k3_needs_three_negative_days(self):
        # only two negative days: k=3 never exits, k=1 does
        rates = _days(1e-5, -1e-5, -1e-5, 1e-5, 1e-5, 1e-5)
        self.assertEqual(simulate_exit_rule(rates, 3)["n_exits"], 0)
        self.assertEqual(simulate_exit_rule(rates, 1)["n_exits"], 1)
        # three negative days: k=3 exits at checkpoint 96
        rates = _days(1e-5, -1e-5, -1e-5, -1e-5, 1e-5, 1e-5)
        r = simulate_exit_rule(rates, 3)
        self.assertEqual(r["transitions"][0],
                         {"hour_idx": 96, "type": "exit"})

    def test_positive_day_resets_streak(self):
        # -, -, +, -, - : never 3 in a row for k=3
        rates = _days(-1e-5, -1e-5, 1e-5, -1e-5, -1e-5, 1e-5)
        self.assertEqual(simulate_exit_rule(rates, 3)["n_exits"], 0)

    def test_ends_out_no_final_exit_cost(self):
        rates = _days(1e-5, -1e-5, -1e-5, -1e-5)
        r = simulate_exit_rule(rates, 1)
        self.assertFalse(r["ended_in_market"])
        self.assertEqual(r["n_reentries"], 0)
        # entry 4.5bp + one exit 4.5bp = 9bp total
        self.assertAlmostEqual(r["cost_usd"], 0.0009 * NOTIONAL)

    def test_exit_rule_avoids_negative_funding(self):
        # long negative stretch: k=1 must beat always-on net
        rates = _days(*([1e-5] * 5 + [-2e-5] * 30 + [1e-5] * 5))
        base = simulate_exit_rule(rates, None)
        k1 = simulate_exit_rule(rates, 1)
        self.assertGreater(k1["net_apr"], base["net_apr"])
        self.assertLess(k1["time_in_market_frac"], 0.5)

    def test_churn_costs_more(self):
        # alternating days: k=1 whipsaws, costs pile up
        rates = _days(*([1e-5, -1e-5] * 20))
        r = simulate_exit_rule(rates, 1)
        self.assertGreater(r["round_trips"], 5)
        self.assertGreater(r["cost_usd"], 0.0009 * NOTIONAL * 5)

    def test_invalid_k(self):
        with self.assertRaises(ValueError):
            simulate_exit_rule(np.zeros(100), 0)


class TestGate(unittest.TestCase):
    def _rules(self, base, k1, k3, k7):
        return {"always_on": {"net_apr": base},
                "exit_k1": {"net_apr": k1},
                "exit_k3": {"net_apr": k3},
                "exit_k7": {"net_apr": k7}}

    def test_pass_when_edge_over_quarter_pp(self):
        g = evaluate_gate(self._rules(0.05, 0.04, 0.053, 0.051))
        self.assertTrue(g["passes"])
        self.assertEqual(g["best_exit_rule"], "exit_k3")

    def test_fail_when_edge_at_or_below_quarter_pp(self):
        g = evaluate_gate(self._rules(0.05, 0.0525, 0.05, 0.049))
        self.assertFalse(g["passes"])   # exactly 0.25pp is not >
        g = evaluate_gate(self._rules(0.05, 0.04, 0.045, 0.048))
        self.assertFalse(g["passes"])


if __name__ == "__main__":
    unittest.main()
