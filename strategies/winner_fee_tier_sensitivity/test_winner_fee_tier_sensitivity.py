"""Synthetic tests for winner_fee_tier_sensitivity. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_fee_tier_sensitivity.fee_tier_sensitivity import (
    analyze, breakeven_bp, tier_pnls, tier_stats)

H = 3_600_000
START = 1773525600000


def frame(pnls, notionals=None, underlying=None):
    n = len(pnls)
    notionals = notionals or [10_000.0] * n
    df = pd.DataFrame({
        "net_pnl": pnls, "gross_pnl": pnls,
        "fees_usd": [0.0009 * x for x in notionals],
        "qty": [x / 100.0 for x in notionals],
        "entry_px": [100.0] * n, "exit_px": [100.0] * n,
        "entry_t": [START + i * H for i in range(n)],
        "exit_t": [START + (i + 1) * H for i in range(n)],
        "coin": ["BTC"] * n})
    if underlying:
        df["underlying"] = underlying
    return df


class TestPrimitives(unittest.TestCase):
    def test_tier_adjustment_arithmetic(self):
        net = np.array([100.0, -50.0])
        notional = np.array([10_000.0, 20_000.0])
        # +10bp over base: -$10 and -$20 respectively.
        self.assertTrue(np.allclose(
            tier_pnls(net, notional, 19), [90.0, -70.0]))
        # 3bp maker naive is 6bp under base: +$6 and +$12.
        self.assertTrue(np.allclose(
            tier_pnls(net, notional, 3), [106.0, -38.0]))
        # Base tier is identity.
        self.assertTrue(np.allclose(
            tier_pnls(net, notional, 9), net))

    def test_breakeven_known(self):
        # net $90 on $30k notional at 9bp -> +30bp of headroom.
        self.assertAlmostEqual(
            breakeven_bp(np.array([60.0, 30.0]),
                         np.array([10_000.0, 20_000.0])), 39.0)
        # Losing book: breakeven below base.
        self.assertAlmostEqual(
            breakeven_bp(np.array([-30.0]), np.array([10_000.0])), -21.0)
        self.assertIsNone(breakeven_bp(np.array([]), np.array([])))

    def test_breakeven_zeroes_net(self):
        rng = np.random.default_rng(5)
        net = rng.normal(25, 90, 200)
        notional = rng.uniform(5_000, 15_000, 200)
        be = breakeven_bp(net, notional)
        self.assertAlmostEqual(
            float(tier_pnls(net, notional, be).sum()), 0.0, places=6)

    def test_tier_stats_pf(self):
        s = tier_stats(np.array([100.0, -50.0, 30.0, -20.0]))
        self.assertAlmostEqual(s["profit_factor"], 130.0 / 70.0)
        self.assertAlmostEqual(s["expectancy_usd"], 15.0)


class TestAnalyze(unittest.TestCase):
    def test_tiers_monotone_and_keys(self):
        rng = np.random.default_rng(3)
        a = analyze(frame(rng.normal(30, 80, 200).tolist()))
        self.assertEqual(set(a["tiers_bp"]),
                         {"3", "9", "11", "15", "20", "30"})
        nets = [a["tiers_bp"][str(t)]["net_pnl_usd"]
                for t in (3, 9, 11, 15, 20, 30)]
        self.assertTrue(all(x > y for x, y in zip(nets, nets[1:])))
        # 9bp tier reproduces the base book exactly.
        self.assertAlmostEqual(a["tiers_bp"]["9"]["net_pnl_usd"],
                               a["total_net_pnl_usd"])
        self.assertAlmostEqual(a["implied_base_fee_bp"], 9.0)

    def test_strong_book_passes(self):
        # exp $50/trade on $10k = 50bp gross of the 9bp base.
        a = analyze(frame([50.0, 50.0] * 50))
        self.assertGreater(a["tiers_bp"]["15"]["net_pnl_usd"], 0)
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertAlmostEqual(a["breakeven_bp"], 59.0)

    def test_thin_book_fails_at_15bp(self):
        # exp $4/trade on $10k: positive at 9bp, dead by 15bp
        # (extra 6bp = $6/trade).
        a = analyze(frame([4.0, 4.0] * 50))
        self.assertGreater(a["tiers_bp"]["9"]["net_pnl_usd"], 0)
        self.assertLess(a["tiers_bp"]["15"]["net_pnl_usd"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([100.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_by_underlying_split(self):
        a = analyze(frame([100.0, -10.0, 50.0, -60.0] * 10,
                          underlying=["dow", "dow",
                                      "hammer", "hammer"] * 10))
        self.assertEqual(set(a["by_underlying"]), {"dow", "hammer"})
        self.assertEqual(
            a["by_underlying"]["dow"]["tiers_bp"]["9"]["trades"], 20)


if __name__ == "__main__":
    unittest.main()
