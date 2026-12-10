"""Unit tests for portfolio_overlay. Synthetic only: no cache, no network.

Run from repo root:
    python3 -m unittest discover -s strategies/portfolio_overlay -t .
"""

import unittest

import numpy as np
import pandas as pd

from strategies.portfolio_overlay import overlay, risk

DAY = overlay.MS_PER_DAY
# 2026-03-16 is a Monday; its day index:
MONDAY = int(pd.Timestamp("2026-03-16", tz="UTC").timestamp() * 1000) // DAY


class TestRisk(unittest.TestCase):
    def test_haircut_model_9bp(self):
        for slug in ("day_of_week_effect", "hammer"):
            r = risk.RISKS[slug]
            self.assertAlmostEqual((r.fee_rate + r.slippage_rate) * 2 * 1e4, 9.0)
            self.assertAlmostEqual(r.fee_rate, 0.00015)
            self.assertAlmostEqual(r.slippage_rate, 0.00030)

    def test_underlying_params_preserved(self):
        self.assertEqual(risk.RISKS["hammer"].max_hold_bars, 120)
        self.assertEqual(risk.RISKS["day_of_week_effect"].max_hold_bars, 30)


class TestDailySeries(unittest.TestCase):
    def test_daily_equity_takes_last_of_day(self):
        t = np.array([0, 3_600_000, DAY, DAY + 3_600_000])
        eq = overlay.daily_equity(t, [100.0, 110.0, 105.0, 99.0])
        self.assertEqual(list(eq.index), [0, 1])
        self.assertEqual(list(eq.to_numpy()), [110.0, 99.0])

    def test_daily_returns(self):
        eq = pd.Series([100.0, 110.0, 99.0], index=[10, 11, 12])
        rets = overlay.daily_returns(eq)
        self.assertEqual(list(rets.index), [11, 12])
        self.assertAlmostEqual(rets.iloc[0], 0.10)
        self.assertAlmostEqual(rets.iloc[1], -0.10)

    def test_day_label(self):
        self.assertEqual(overlay.day_label(MONDAY), "2026-03-16")


class TestInverseVol(unittest.TestCase):
    def _coin_rets(self, vol_scale, n=60, start=None):
        # Alternating returns with known stdev ~ vol_scale.
        start = MONDAY - 40 if start is None else start
        vals = np.tile([vol_scale, -vol_scale], n // 2)
        return pd.Series(vals, index=np.arange(start, start + n))

    def test_equal_until_history_ready(self):
        days = list(range(MONDAY, MONDAY + 7))
        coin_rets = {"BTC": self._coin_rets(0.01, n=10),
                     "ETH": self._coin_rets(0.02, n=10)}
        w = overlay.inverse_vol_weights(days, ["BTC", "ETH"], coin_rets)
        np.testing.assert_allclose(w.to_numpy(), 0.5)

    def test_inverse_vol_weights_sum_and_order(self):
        days = list(range(MONDAY, MONDAY + 7))
        coin_rets = {"BTC": self._coin_rets(0.01),
                     "ETH": self._coin_rets(0.02)}
        w = overlay.inverse_vol_weights(days, ["BTC", "ETH"], coin_rets)
        np.testing.assert_allclose(w.sum(axis=1).to_numpy(), 1.0)
        # BTC vol half of ETH -> weight 2/3 vs 1/3.
        self.assertAlmostEqual(w.iloc[0, 0], 2 / 3, places=6)
        self.assertAlmostEqual(w.iloc[0, 1], 1 / 3, places=6)

    def test_no_lookahead_future_returns_ignored(self):
        days = list(range(MONDAY, MONDAY + 7))
        base = {"BTC": self._coin_rets(0.01), "ETH": self._coin_rets(0.02)}
        shocked = {c: s.copy() for c, s in base.items()}
        shocked["BTC"].loc[MONDAY + 1] = 5.0  # future shock, same week
        w1 = overlay.inverse_vol_weights(days, ["BTC", "ETH"], base)
        w2 = overlay.inverse_vol_weights(days, ["BTC", "ETH"], shocked)
        pd.testing.assert_frame_equal(w1, w2)

    def test_weekly_hold_then_rebalance(self):
        days = list(range(MONDAY, MONDAY + 14))
        btc = self._coin_rets(0.01, n=80)
        eth = self._coin_rets(0.02, n=80)
        # ETH vol collapses after the first Monday: second week differs.
        eth.loc[eth.index >= MONDAY] = 0.0001
        w = overlay.inverse_vol_weights(days, ["BTC", "ETH"],
                                         {"BTC": btc, "ETH": eth})
        first_week = w.iloc[:7].to_numpy()
        np.testing.assert_allclose(first_week, np.tile(first_week[0], (7, 1)))
        self.assertNotAlmostEqual(w.iloc[7, 0], w.iloc[0, 0], places=3)


class TestThrottle(unittest.TestCase):
    def test_never_triggers_on_small_dd(self):
        rets = pd.Series([-0.02, 0.01, -0.01, 0.03], index=range(4))
        exp = overlay.throttle_exposure(rets)
        np.testing.assert_allclose(exp.to_numpy(), 1.0)

    def test_halves_after_dd_breach_next_day(self):
        # -6% then -6%: DD after day1 = -11.64% -> day2 halved.
        rets = pd.Series([-0.06, -0.06, 0.10], index=range(3))
        exp = overlay.throttle_exposure(rets)
        self.assertEqual(list(exp.to_numpy()), [1.0, 1.0, 0.5])

    def test_no_lookahead_same_day(self):
        # A single -20% day is taken at full exposure; halving is next day.
        rets = pd.Series([-0.20, 0.0], index=range(2))
        exp = overlay.throttle_exposure(rets)
        self.assertEqual(list(exp.to_numpy()), [1.0, 0.5])

    def test_restores_when_dd_recovers(self):
        # Crash to -20% (halved), then strong recovery at half exposure
        # until DD > -5%, then full exposure resumes the day after.
        rets = pd.Series([-0.20] + [0.10] * 10, index=range(11))
        exp = overlay.throttle_exposure(rets)
        self.assertEqual(exp.iloc[1], 0.5)
        self.assertEqual(exp.iloc[-1], 1.0)
        # Once restored it stays restored while DD keeps shrinking.
        restored = int(np.argmax(exp.to_numpy()[1:] == 1.0)) + 1
        np.testing.assert_allclose(exp.to_numpy()[restored:], 1.0)


class TestMetricsAndGate(unittest.TestCase):
    def test_portfolio_metrics(self):
        rets = pd.Series([0.10, -0.10] + [0.0] * 5, index=range(MONDAY, MONDAY + 7))
        m = overlay.portfolio_metrics(rets, 60_000.0)
        self.assertAlmostEqual(m["net_pnl_usd"], 60_000 * (1.1 * 0.9 - 1))
        self.assertAlmostEqual(m["max_dd_pct"], -10.0)
        self.assertAlmostEqual(m["worst_week_pct"], (1.1 * 0.9 - 1) * 100)
        self.assertEqual(m["worst_week_end"], overlay.day_label(MONDAY + 6))

    def test_gate_pass_and_fail(self):
        base = {"net_pnl_usd": 1000.0, "max_dd_pct": -10.0}
        good = {"net_pnl_usd": 850.0, "max_dd_pct": -7.0}
        g = overlay.evaluate_gate(base, good)
        self.assertTrue(g["passes"])
        self.assertAlmostEqual(g["maxdd_improvement_rel"], 0.30)
        self.assertAlmostEqual(g["net_retention"], 0.85)

        dd_fail = {"net_pnl_usd": 990.0, "max_dd_pct": -9.0}
        self.assertFalse(overlay.evaluate_gate(base, dd_fail)["passes"])
        net_fail = {"net_pnl_usd": 700.0, "max_dd_pct": -5.0}
        self.assertFalse(overlay.evaluate_gate(base, net_fail)["passes"])


if __name__ == "__main__":
    unittest.main()
