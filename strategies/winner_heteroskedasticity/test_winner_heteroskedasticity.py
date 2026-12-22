"""Synthetic tests for winner_heteroskedasticity. No cache/network."""

import unittest
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from strategies.winner_heteroskedasticity.heteroskedasticity import (
    analyze, f_survival, group_stats, levene_test, regularized_beta,
    variance_ratio)

H = 3_600_000


def month_ms(year, month, day=15):
    return int(datetime(year, month, day, tzinfo=timezone.utc).timestamp()
               * 1000)


def frame(month_pnls, underlying=None, coin=None):
    rows = []
    for (y, m), pnls in month_pnls:
        base = month_ms(y, m)
        for i, p in enumerate(pnls):
            rows.append({"net_pnl": float(p), "gross_pnl": float(p),
                         "fees_usd": 0.0, "entry_t": base + i * H,
                         "exit_t": base + (i + 1) * H})
    df = pd.DataFrame(rows)
    df["underlying"] = underlying or ["day_of_week_effect"] * len(df)
    df["coin"] = coin or ["BTC"] * len(df)
    return df


class TestBetaAndF(unittest.TestCase):
    def test_regularized_beta_known_values(self):
        self.assertAlmostEqual(regularized_beta(0.5, 1.0, 1.0), 0.5)
        self.assertAlmostEqual(regularized_beta(0.3, 1.0, 1.0), 0.3)
        self.assertEqual(regularized_beta(0.0, 2.0, 3.0), 0.0)
        self.assertEqual(regularized_beta(1.0, 2.0, 3.0), 1.0)
        # I_x(2,2) = 3x^2 - 2x^3
        self.assertAlmostEqual(regularized_beta(0.4, 2.0, 2.0),
                               3 * 0.16 - 2 * 0.064, places=10)

    def test_f_survival_known_critical_values(self):
        # F(1,10) 95th pct = 4.9646; F(3,20) 95th pct = 3.0984.
        self.assertAlmostEqual(f_survival(4.9646, 1, 10), 0.05, places=3)
        self.assertAlmostEqual(f_survival(3.0984, 3, 20), 0.05, places=3)
        self.assertEqual(f_survival(0.0, 3, 20), 1.0)
        self.assertLess(f_survival(10.0, 3, 20), f_survival(2.0, 3, 20))


class TestLevene(unittest.TestCase):
    def test_identical_groups_p_near_one(self):
        rng = np.random.default_rng(1)
        g = rng.normal(0, 100, 200)
        res = levene_test([g, g.copy(), g.copy()], center="median")
        self.assertAlmostEqual(res["f_stat"], 0.0, places=9)
        self.assertAlmostEqual(res["p_value"], 1.0, places=9)

    def test_wildly_different_scales_detected(self):
        rng = np.random.default_rng(2)
        res = levene_test([rng.normal(0, 10, 200),
                           rng.normal(0, 300, 200)], center="median")
        self.assertLess(res["p_value"], 1e-10)
        res_mean = levene_test([rng.normal(0, 10, 200),
                                rng.normal(0, 300, 200)], center="mean")
        self.assertLess(res_mean["p_value"], 1e-10)

    def test_same_scale_not_rejected(self):
        rng = np.random.default_rng(3)
        res = levene_test([rng.normal(0, 100, 300),
                           rng.normal(50, 100, 300),
                           rng.normal(-20, 100, 300)], center="median")
        self.assertGreater(res["p_value"], 0.01)

    def test_degenerate_groups(self):
        res = levene_test([np.array([1.0, 2.0])], center="median")
        self.assertEqual(res["p_value"], 1.0)


class TestAnalyze(unittest.TestCase):
    def test_group_stats_and_ratio(self):
        s = group_stats(np.array([10.0, -10.0, 20.0, -20.0]))
        self.assertEqual(s["trades"], 4)
        self.assertAlmostEqual(s["mean_usd"], 0.0)
        self.assertAlmostEqual(s["variance_usd2"], 1000.0 / 3.0)
        vr = variance_ratio({"a": {"trades": 5, "variance_usd2": 400.0},
                             "b": {"trades": 5, "variance_usd2": 100.0},
                             "c": {"trades": 1, "variance_usd2": 9999.0}})
        self.assertEqual(vr["ratio"], 4.0)
        self.assertEqual((vr["max_group"], vr["min_group"]), ("a", "b"))

    def test_homoskedastic_months_pass_gate(self):
        rng = np.random.default_rng(4)
        df = frame([((2026, m), rng.normal(20, 100, 40))
                    for m in (4, 5, 6, 7)])
        a = analyze(df)
        self.assertEqual(a["gate_months"],
                         ["2026-04", "2026-05", "2026-06", "2026-07"])
        self.assertLess(a["gate"]["monthly_variance_ratio"], 4.0)
        self.assertTrue(a["gate"]["passes"])

    def test_heteroskedastic_months_fail_gate(self):
        rng = np.random.default_rng(5)
        df = frame([((2026, 4), rng.normal(0, 20, 40)),
                    ((2026, 5), rng.normal(0, 400, 40))])
        a = analyze(df)
        self.assertGreater(a["gate"]["monthly_variance_ratio"], 4.0)
        self.assertLess(a["gate"]["brown_forsythe_p"], 0.01)
        self.assertFalse(a["gate"]["passes"])

    def test_small_months_excluded_from_gate(self):
        rng = np.random.default_rng(6)
        df = frame([((2026, 4), rng.normal(0, 100, 40)),
                    ((2026, 5), rng.normal(0, 100, 40)),
                    ((2026, 6), rng.normal(0, 5000, 5))])  # n<15: no gate
        a = analyze(df)
        self.assertEqual(a["gate_months"], ["2026-04", "2026-05"])
        self.assertIn("2026-06", a["by_month"])
        self.assertTrue(a["gate"]["passes"])

    def test_coin_and_underlying_splits(self):
        rng = np.random.default_rng(7)
        pnls = rng.normal(0, 100, 80)
        df = frame([((2026, 4), pnls[:40]), ((2026, 5), pnls[40:])],
                   underlying=["day_of_week_effect", "hammer"] * 40,
                   coin=["BTC", "ETH"] * 40)
        a = analyze(df)
        self.assertEqual(a["by_underlying"]["hammer"]["trades"], 40)
        self.assertEqual(a["by_coin"]["ETH"]["trades"], 40)
        self.assertIsNotNone(a["by_coin_variance_ratio"]["ratio"])

    def test_too_few_fails_closed_and_empty(self):
        rng = np.random.default_rng(8)
        a = analyze(frame([((2026, 4), rng.normal(0, 100, 10))]))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        empty = analyze(frame([]))
        self.assertFalse(empty["gate"]["passes"])
        self.assertEqual(empty["trades"], 0)


if __name__ == "__main__":
    unittest.main()
