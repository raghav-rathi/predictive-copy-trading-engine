"""Synthetic tests for winner_var_es. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_var_es.var_es import analyze, daily_series, var_es

H = 3_600_000
START = 1773525600000


def frame(pnls, underlying=None, exit_offsets_h=None):
    n = len(pnls)
    offs = exit_offsets_h or list(range(1, n + 1))
    df = pd.DataFrame({"net_pnl": pnls, "gross_pnl": pnls,
                       "fees_usd": [0.0] * n,
                       "entry_t": [START + i * H for i in range(n)],
                       "exit_t": [START + o * H for o in offs],
                       "coin": ["BTC"] * n})
    if underlying:
        df["underlying"] = underlying
    return df


class TestVarEs(unittest.TestCase):
    def test_var_es_loss_positive_known(self):
        # pnl = -100..99 step1 (200 obs): losses = -99..100.
        pnl = np.arange(-100.0, 100.0)
        v95 = var_es(pnl, 0.95)
        # 95th pct of losses: index 0.95*199=189.05 -> 90.05
        self.assertAlmostEqual(v95["var_usd"], 90.05)
        self.assertGreater(v95["es_usd"], v95["var_usd"])
        self.assertAlmostEqual(v95["es_usd"], np.mean(np.arange(91., 101.)))
        v99 = var_es(pnl, 0.99)
        self.assertGreater(v99["var_usd"], v95["var_usd"])
        self.assertGreaterEqual(v99["es_usd"], v99["var_usd"])

    def test_es_ge_var_and_tail_obs(self):
        rng = np.random.default_rng(1)
        pnl = rng.normal(20.0, 150.0, 1000)
        for alpha in (0.95, 0.99):
            v = var_es(pnl, alpha)
            self.assertGreaterEqual(v["es_usd"], v["var_usd"])
            self.assertGreater(v["tail_obs"], 0)
        self.assertLess(var_es(pnl, 0.99)["tail_obs"],
                        var_es(pnl, 0.95)["tail_obs"])

    def test_all_profitable_negative_var(self):
        v = var_es(np.arange(10.0, 110.0), 0.95)
        self.assertLess(v["var_usd"], 0.0)  # tail quantile still a gain
        self.assertEqual(var_es(np.array([]), 0.95)["var_usd"], 0.0)

    def test_daily_aggregation_with_zero_days(self):
        df = pd.DataFrame({
            "net_pnl": [10.0, 5.0, -3.0],
            "exit_t": [START, START + H, START + 2 * 86_400_000]})
        self.assertEqual(list(daily_series(df)), [15.0, 0.0, -3.0])
        self.assertEqual(len(daily_series(frame([]))), 0)

    def test_small_tail_passes_gate(self):
        rng = np.random.default_rng(7)
        # One exit per day -> daily == per-trade distribution.
        a = analyze(frame(list(rng.normal(30.0, 80.0, 400)),
                          exit_offsets_h=[24 * i for i in range(400)]))
        self.assertLessEqual(a["gate"]["per_trade_es95_usd"], 300.0)
        self.assertLessEqual(a["gate"]["daily_var99_usd"], 600.0)
        self.assertTrue(a["gate"]["passes"])

    def test_fat_tail_fails_gate(self):
        rng = np.random.default_rng(7)
        a = analyze(frame(list(rng.normal(0.0, 400.0, 400)),
                          exit_offsets_h=[24 * i for i in range(400)]))
        self.assertGreater(a["gate"]["per_trade_es95_usd"], 300.0)
        self.assertFalse(a["gate"]["passes"])

    def test_daily_var_catches_clustered_losses(self):
        # Small per-trade losses, but 20 same-day losses stack up:
        # per-trade ES95 fine, daily VaR99 blows the $600 budget.
        pnls = [50.0] * 90 + [-100.0] * 20
        offs = ([24 * i for i in range(90)]
                + [24 * 90] * 10 + [24 * 91] * 10)
        a = analyze(frame(pnls, exit_offsets_h=offs))
        self.assertLessEqual(a["gate"]["per_trade_es95_usd"], 300.0)
        self.assertGreater(a["gate"]["daily_var99_usd"], 600.0)
        self.assertFalse(a["gate"]["passes"])

    def test_by_underlying_split(self):
        rng = np.random.default_rng(2)
        a = analyze(frame(list(rng.normal(10.0, 100.0, 120)),
                          ["day_of_week_effect", "hammer"] * 60))
        self.assertEqual(a["by_underlying"]["hammer"]["trades"], 60)
        self.assertIn("var99", a["by_underlying"]["hammer"])
        self.assertGreater(a["daily"]["days"], 0)
        self.assertIn("hammer", a["daily_by_underlying"])

    def test_too_few_fails_closed_and_empty(self):
        a = analyze(frame([10.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertFalse(analyze(frame([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
