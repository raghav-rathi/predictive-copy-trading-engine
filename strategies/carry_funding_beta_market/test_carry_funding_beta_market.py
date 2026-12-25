"""Synthetic tests for carry_funding_beta_market. No cache/network."""

import unittest

import numpy as np

from strategies.carry_funding_beta_market.beta_market import (
    beta_stats, daily_income, daily_log_returns)

H = 3_600_000
DAY = 86_400_000
START_DAY = 20000


class TestDailyIncome(unittest.TestCase):
    def test_full_days_kept_partial_dropped(self):
        t, r = [], []
        for d in range(3):
            for h in range(24):
                t.append((START_DAY + d) * DAY + h * H)
                r.append([1e-5, 2e-5, 3e-5])
        for h in range(5):  # partial day
            t.append((START_DAY + 3) * DAY + h * H)
            r.append([9e-5, 9e-5, 9e-5])
        days, income = daily_income(np.array(t), np.array(r))
        self.assertEqual(len(days), 3)
        # 24h x 3e-5 x $10k = $7.20
        self.assertAlmostEqual(income[0, 2], 7.2)

    def test_negative_funding_negative_income(self):
        t = np.array([START_DAY * DAY + h * H for h in range(24)])
        r = np.full((24, 3), -1e-5)
        _, income = daily_income(t, r)
        self.assertAlmostEqual(income[0, 0], -2.4)


class TestDailyLogReturns(unittest.TestCase):
    def test_last_close_vs_prev_day(self):
        t, c = [], []
        for d, close in [(0, 100.0), (1, 110.0), (2, 99.0)]:
            for h in range(24):
                t.append((START_DAY + d) * DAY + h * H)
                c.append(close if h == 23 else 50.0)
        rets = daily_log_returns(np.array(t), np.array(c))
        self.assertNotIn(START_DAY, rets)  # no previous day
        self.assertAlmostEqual(rets[START_DAY + 1], np.log(1.1))
        self.assertAlmostEqual(rets[START_DAY + 2], np.log(0.9))

    def test_gap_day_breaks_return(self):
        t = np.array([START_DAY * DAY, (START_DAY + 2) * DAY])
        rets = daily_log_returns(t, np.array([100.0, 110.0]))
        self.assertEqual(rets, {})


class TestBetaStats(unittest.TestCase):
    def test_perfect_positive_beta(self):
        ret = np.array([-0.02, -0.01, 0.0, 0.01, 0.02] * 4)
        income = 5.0 + 200.0 * ret  # $2 per 1% move
        s = beta_stats(income, ret)
        self.assertAlmostEqual(s["corr"], 1.0)
        self.assertAlmostEqual(s["beta_usd_per_1pct"], 2.0)
        self.assertAlmostEqual(s["intercept_usd"], 5.0)
        self.assertAlmostEqual(s["down_day_corr"], 1.0)
        self.assertLess(s["mean_income_down_usd"],
                        s["mean_income_up_usd"])

    def test_uncorrelated_income(self):
        rng = np.random.default_rng(3)
        ret = rng.normal(0, 0.02, 2000)
        income = rng.normal(6.0, 3.0, 2000)
        s = beta_stats(income, ret)
        self.assertLess(abs(s["corr"]), 0.1)
        self.assertLess(abs(s["beta_usd_per_1pct"]), 0.2)

    def test_down_day_count_and_means(self):
        ret = np.array([-0.01, 0.02, -0.03, 0.01])
        income = np.array([1.0, 3.0, 2.0, 4.0])
        s = beta_stats(income, ret)
        self.assertEqual(s["down_days"], 2)
        self.assertAlmostEqual(s["mean_income_down_usd"], 1.5)
        self.assertAlmostEqual(s["mean_income_up_usd"], 3.5)

    def test_degenerate_inputs(self):
        s = beta_stats(np.array([1.0, 2.0]), np.array([0.01, -0.01]))
        self.assertIsNone(s["corr"])
        s = beta_stats(np.ones(10), np.zeros(10))
        self.assertIsNone(s["corr"])


if __name__ == "__main__":
    unittest.main()
