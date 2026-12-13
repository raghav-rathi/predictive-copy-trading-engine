"""Synthetic-only tests for winner_tail_risk (no network/cache)."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_tail_risk import risk as cfg
from strategies.winner_tail_risk import tail_risk as tr


def trades(pnls, exit_days=None):
    n = len(pnls)
    return pd.DataFrame({
        "net_pnl": [float(x) for x in pnls],
        "gross_pnl": [float(x) + 1.0 for x in pnls],
        "fees_usd": [1.0] * n,
        "exit_t": [(d * 86_400_000) for d in (exit_days or range(n))],
    })


class TestCvar(unittest.TestCase):
    def test_cvar95_k_and_mean(self):
        # n=100 -> k=ceil(5)=5, worst five are -50..-10 step 10.
        pnls = [-50, -40, -30, -20, -10] + [5.0] * 95
        c = tr.cvar(pnls, 0.95)
        self.assertEqual(c["k"], 5)
        self.assertAlmostEqual(c["cvar_usd"], -30.0)
        self.assertAlmostEqual(c["var_threshold_usd"], -10.0)

    def test_cvar99_and_empty(self):
        pnls = [-99.0] + [1.0] * 99
        c = tr.cvar(pnls, 0.99)  # k=ceil(1)=1
        self.assertEqual(c["k"], 1)
        self.assertAlmostEqual(c["cvar_usd"], -99.0)
        self.assertEqual(tr.cvar([], 0.95)["k"], 0)


class TestWorstKShare(unittest.TestCase):
    def test_share(self):
        # Gross losses 10+20+...+100=550 for worst10, plus -5 extra.
        pnls = [-10 * i for i in range(1, 11)] + [-5.0, 1000.0]
        w = tr.worst_k_share(pnls, 10)
        self.assertAlmostEqual(w["gross_loss_usd"], 555.0)
        self.assertAlmostEqual(w["worst_k_loss_usd"], 550.0)
        self.assertAlmostEqual(w["share"], 550.0 / 555.0)
        self.assertAlmostEqual(w["worst_trade_usd"], -100.0)
        self.assertAlmostEqual(w["best_trade_usd"], 1000.0)

    def test_no_losses_share_zero(self):
        self.assertEqual(tr.worst_k_share([1.0, 2.0])["share"], 0.0)


class TestMoments(unittest.TestCase):
    def test_symmetric_skew_zero(self):
        m = tr.skew_kurtosis([-2, -1, 0, 1, 2])
        self.assertAlmostEqual(m["skew"], 0.0)
        self.assertLess(m["excess_kurtosis"], 0.0)  # platykurtic

    def test_right_tail_positive_skew(self):
        m = tr.skew_kurtosis([-1.0] * 9 + [20.0])
        self.assertGreater(m["skew"], 1.0)
        self.assertGreater(m["excess_kurtosis"], 0.0)


class TestTradeTailAndGate(unittest.TestCase):
    def test_trade_tail_aggregates(self):
        t = tr.trade_tail(trades([10.0, -4.0, 6.0]))
        self.assertEqual(t["trades"], 3)
        self.assertAlmostEqual(t["net_pnl_usd"], 12.0)
        self.assertAlmostEqual(t["gross_pnl_usd"], 15.0)
        self.assertAlmostEqual(t["expectancy_usd"], 4.0)

    def test_gate_passes_bounded_tails(self):
        # exp = (90*10 - 10*5)/100 = 8.5; CVaR95 = -5 > -25.5;
        # worst10 = all losses -> share 100% ... use more losers:
        pnls = [10.0] * 60 + [-5.0] * 40  # exp 4, worst10 share 50/200
        gate = tr.evaluate_gate(tr.trade_tail(trades(pnls)))
        self.assertAlmostEqual(gate["worst10_share_of_gross_losses"], 0.25)
        self.assertTrue(gate["passes"])

    def test_gate_fails_deep_cvar(self):
        pnls = [10.0] * 90 + [-200.0] * 10  # exp -11, CVaR95 -200
        gate = tr.evaluate_gate(tr.trade_tail(trades(pnls)))
        self.assertFalse(gate["cvar95_gt_minus_3x_expectancy"])
        self.assertFalse(gate["passes"])

    def test_gate_fails_concentrated_losses(self):
        # CVaR95 shallow vs exp, but worst10 = nearly all losses.
        pnls = [50.0] * 90 + [-30.0] * 10
        gate = tr.evaluate_gate(tr.trade_tail(trades(pnls)))
        self.assertTrue(gate["cvar95_gt_minus_3x_expectancy"])
        self.assertFalse(gate["worst10_share_lt_40pct"])
        self.assertFalse(gate["passes"])

    def test_empty_fails_closed(self):
        self.assertFalse(tr.evaluate_gate(tr.trade_tail(trades([])))["passes"])


class TestDailyStats(unittest.TestCase):
    def test_daily_metrics(self):
        # 4 UTC days, equity 100 -> 110 -> 99 -> 118.8
        t = np.array([0, 86_400_000, 2 * 86_400_000, 3 * 86_400_000])
        eq = np.array([100.0, 110.0, 99.0, 118.8])
        d = tr.daily_equity_stats(t, eq, trades([5.0, -8.0],
                                                exit_days=[1, 2]))
        self.assertEqual(d["days"], 4)
        self.assertAlmostEqual(d["max_single_day_loss_usd"], -11.0)
        self.assertAlmostEqual(d["max_single_day_loss_pct"], -10.0)
        self.assertAlmostEqual(d["worst_exit_day_realised_usd"], -8.0)
        # rets +0.10, -0.10, +0.20: gain-to-pain = 0.20/0.10 = 2
        self.assertAlmostEqual(d["gain_to_pain"], 2.0)
        self.assertGreater(d["sortino_annualised"], 0.0)
        self.assertAlmostEqual(d["positive_day_share"], 2 / 3)

    def test_last_bar_of_day_wins(self):
        t = np.array([0, 3_600_000, 86_400_000])
        eq = np.array([100.0, 50.0, 50.0])  # day0 close is 50, not 100
        d = tr.daily_equity_stats(t, eq)
        self.assertEqual(d["days"], 2)
        self.assertAlmostEqual(d["max_single_day_loss_usd"], 0.0)


class TestRiskConstants(unittest.TestCase):
    def test_window_and_costs(self):
        self.assertEqual(cfg.START_MS, 1773525600000)
        self.assertEqual(cfg.END_MS, 1797170400000)
        for haircut, taker in ((cfg.RISK_DOWE_HAIRCUT, cfg.RISK_DOWE_TAKER),
                               (cfg.RISK_HAMMER_HAIRCUT, cfg.RISK_HAMMER_TAKER)):
            self.assertAlmostEqual(
                2 * (haircut.fee_rate + haircut.slippage_rate), 0.0009)
            self.assertAlmostEqual(
                2 * (taker.fee_rate + taker.slippage_rate), 0.0011)


if __name__ == "__main__":
    unittest.main()
