"""Synthetic tests for carry_basket_weighting_sweep.

No cache/network."""

import unittest

import numpy as np

from strategies.carry_basket_weighting_sweep.weighting_sweep import (
    equal_weights, evaluate_gate, evaluate_scheme,
    funding_proportional_weights, inverse_volatility_weights,
    weight_schedule)

NOTIONAL = 30_000.0


class TestWeightFuncs(unittest.TestCase):
    def test_equal(self):
        w = equal_weights(3)
        self.assertTrue(np.allclose(w, [1 / 3] * 3))
        with self.assertRaises(ValueError):
            equal_weights(0)

    def test_funding_proportional_floors_negatives(self):
        # means: +2e-5, -1e-5, +1e-5 -> weights 2/3, 0, 1/3
        trailing = np.tile(np.array([2e-5, -1e-5, 1e-5]), (100, 1))
        w = funding_proportional_weights(trailing)
        self.assertTrue(np.allclose(w, [2 / 3, 0.0, 1 / 3]))

    def test_funding_proportional_all_negative_falls_back(self):
        trailing = np.tile(np.array([-2e-5, -1e-5, 0.0]), (50, 1))
        w = funding_proportional_weights(trailing)
        self.assertTrue(np.allclose(w, [1 / 3] * 3))

    def test_inverse_volatility_prefers_steady_coin(self):
        rng = np.random.default_rng(7)
        steady = rng.normal(1e-5, 1e-6, 500)
        wild = rng.normal(1e-5, 4e-5, 500)
        mid = rng.normal(1e-5, 1e-5, 500)
        w = inverse_volatility_weights(
            np.column_stack([steady, wild, mid]))
        self.assertAlmostEqual(float(w.sum()), 1.0)
        self.assertGreater(w[0], w[2])
        self.assertGreater(w[2], w[1])

    def test_inverse_volatility_exact_ratio(self):
        # alternating +/-a has std a*sqrt(n/(n-1)); ratio cancels
        a = np.tile([1e-5, -1e-5], 50)
        b = np.tile([3e-5, -3e-5], 50)
        w = inverse_volatility_weights(np.column_stack([a, b]))
        self.assertTrue(np.allclose(w, [0.75, 0.25]))


class TestWeightSchedule(unittest.TestCase):
    def test_equal_scheme_never_rebalances(self):
        rates = np.full((2000, 3), 1e-5)
        weights, records = weight_schedule(rates, "equal")
        self.assertEqual(records, [])
        self.assertTrue(np.allclose(weights, 1 / 3))

    def test_first_month_equal_then_tilt_no_lookahead(self):
        # coin 0 pays richly in month 1, nothing after; the tilt
        # set at hour 720 must reflect month 1 only
        rates = np.zeros((2160, 3))
        rates[:720, 0] = 3e-5
        rates[:720, 1:] = 0.0
        weights, records = weight_schedule(
            rates, "funding_proportional")
        self.assertTrue(np.allclose(weights[:720], 1 / 3))
        self.assertTrue(np.allclose(weights[720], [1.0, 0.0, 0.0]))
        # month 2 trailing means are all zero -> back to equal
        self.assertTrue(np.allclose(weights[1440], 1 / 3))
        self.assertEqual([r["hour_idx"] for r in records],
                         [720, 1440])
        # turnover: 0.5*(|1-1/3|+|0-1/3|+|0-1/3|) = 2/3 each time
        for r in records:
            self.assertAlmostEqual(r["turnover_oneway"], 2 / 3)

    def test_unknown_scheme_raises(self):
        with self.assertRaises(ValueError):
            weight_schedule(np.zeros((10, 3)), "momentum")


class TestEvaluateScheme(unittest.TestCase):
    def test_constant_funding_arithmetic(self):
        # 8760h at 1e-5/hr equal weight: gross 8.76%, drag 2%,
        # entry+exit 9bp over exactly 1yr, no turnover
        rates = np.full((8760, 3), 1e-5)
        weights = np.tile([1 / 3] * 3, (8760, 1))
        s = evaluate_scheme(rates, weights, 0.0, 9.0, 0.02,
                            NOTIONAL)
        self.assertAlmostEqual(s["gross_apr"], 0.0876)
        self.assertAlmostEqual(s["net_apr"], 0.0876 - 0.02 - 0.0009)
        self.assertAlmostEqual(s["net_apr"],
                               s["net_apr_before_turnover"])
        self.assertAlmostEqual(s["funding_usd"], 0.0876 * NOTIONAL)

    def test_turnover_cost_charged_on_moved_notional(self):
        rates = np.full((8760, 3), 1e-5)
        weights = np.tile([1 / 3] * 3, (8760, 1))
        s = evaluate_scheme(rates, weights, 2.0, 9.0, 0.02,
                            NOTIONAL)
        # 2.0x basket moved at 9bp = 18bp of notional over 1yr
        self.assertAlmostEqual(
            s["net_apr_before_turnover"] - s["net_apr"], 0.0018)
        self.assertAlmostEqual(s["turnover_cost_usd"],
                               0.0018 * NOTIONAL)

    def test_concentration_picks_rich_coin(self):
        rates = np.column_stack([np.full(8760, 3e-5),
                                 np.zeros(8760), np.zeros(8760)])
        conc = evaluate_scheme(rates, np.tile([1.0, 0, 0],
                                              (8760, 1)))
        eq = evaluate_scheme(rates, np.tile([1 / 3] * 3,
                                            (8760, 1)))
        self.assertGreater(conc["gross_apr"], eq["gross_apr"])
        self.assertAlmostEqual(
            conc["per_coin_funding_usd"]["BTC"],
            conc["funding_usd"])


class TestGate(unittest.TestCase):
    def _schemes(self, eq, fp, iv):
        return {"equal": {"net_apr": eq},
                "funding_proportional": {"net_apr": fp},
                "inverse_volatility": {"net_apr": iv}}

    def test_pass_when_edge_over_half_pp(self):
        g = evaluate_gate(self._schemes(0.05, 0.056, 0.049))
        self.assertTrue(g["passes"])
        self.assertEqual(g["best_non_equal_scheme"],
                         "funding_proportional")

    def test_fail_when_edge_at_or_below_half_pp(self):
        g = evaluate_gate(self._schemes(0.05, 0.055, 0.054))
        self.assertFalse(g["passes"])   # exactly 0.5pp is not >
        g = evaluate_gate(self._schemes(0.05, 0.04, 0.045))
        self.assertFalse(g["passes"])


if __name__ == "__main__":
    unittest.main()
