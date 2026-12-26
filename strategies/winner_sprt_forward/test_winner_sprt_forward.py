"""Synthetic tests for winner_sprt_forward. No cache/network."""

import math
import unittest

import numpy as np
import pandas as pd

from strategies.winner_sprt_forward import risk as R
from strategies.winner_sprt_forward.sprt_forward import (
    additional_trades_to_cross_a, analyze, cum_threshold, decision,
    log_likelihood_ratio)

H = 3_600_000
START = 1773525600000


def frame(pnls, underlying=None):
    n = len(pnls)
    df = pd.DataFrame({"net_pnl": pnls, "gross_pnl": pnls,
                       "fees_usd": [0.0] * n,
                       "entry_t": [START + i * H for i in range(n)],
                       "exit_t": [START + (i + 1) * H for i in range(n)],
                       "coin": ["BTC"] * n})
    if underlying:
        df["underlying"] = underlying
    return df


class TestBoundaries(unittest.TestCase):
    def test_wald_boundaries_alpha_beta_5pct(self):
        self.assertAlmostEqual(R.BOUNDARY_A, math.log(19))
        self.assertAlmostEqual(R.BOUNDARY_B, -math.log(19))
        self.assertAlmostEqual(R.BOUNDARY_A, 2.9444389791664403)

    def test_decision_regions(self):
        self.assertEqual(decision(R.BOUNDARY_A), "accept_h1")
        self.assertEqual(decision(R.BOUNDARY_A + 1), "accept_h1")
        self.assertEqual(decision(R.BOUNDARY_B), "accept_h0")
        self.assertEqual(decision(R.BOUNDARY_B - 1), "accept_h0")
        self.assertEqual(decision(0.0), "continue")


class TestLLR(unittest.TestCase):
    def test_known_value(self):
        # mu=25, sigma=100, n=16, cum=-1180.2206699729713:
        # LLR = (25/10000) * (-1180.2206699729713 - 200)
        llr = log_likelihood_ratio(25.0, 100.0, 16, -1180.2206699729713)
        self.assertAlmostEqual(
            llr, 0.0025 * (-1380.2206699729713), places=12)

    def test_zero_forward_is_zero(self):
        self.assertEqual(log_likelihood_ratio(25.0, 100.0, 0, 0.0), 0.0)

    def test_cum_at_half_mu_gives_zero(self):
        # cum = n*mu/2 is the indifference point.
        self.assertAlmostEqual(
            log_likelihood_ratio(25.0, 100.0, 16, 200.0), 0.0)

    def test_monotone_in_cum(self):
        a = log_likelihood_ratio(25.0, 100.0, 16, -500.0)
        b = log_likelihood_ratio(25.0, 100.0, 16, 500.0)
        self.assertLess(a, b)

    def test_bad_sigma_raises(self):
        with self.assertRaises(ValueError):
            log_likelihood_ratio(25.0, 0.0, 16, 0.0)


class TestAdditionalTrades(unittest.TestCase):
    def test_known_value(self):
        # mu=25, sigma=100: increment = 625/20000 = 0.03125/trade.
        # From LLR=0 to A=ln19: exact 94.222..., ceiling 95.
        out = additional_trades_to_cross_a(25.0, 100.0, 0.0)
        self.assertAlmostEqual(out["llr_increment_per_trade_at_mu"],
                               0.03125)
        self.assertAlmostEqual(out["additional_trades_exact"],
                               math.log(19) / 0.03125)
        self.assertEqual(out["additional_trades"], 95)
        # 94 trades fall short, 95 cross.
        self.assertLess(94 * 0.03125, math.log(19))
        self.assertGreaterEqual(95 * 0.03125, math.log(19))

    def test_already_crossed(self):
        out = additional_trades_to_cross_a(25.0, 100.0, R.BOUNDARY_A)
        self.assertEqual(out["additional_trades"], 0)

    def test_zero_mu_never_crosses(self):
        out = additional_trades_to_cross_a(0.0, 100.0, -1.0)
        self.assertIsNone(out["additional_trades"])


class TestCumThreshold(unittest.TestCase):
    def test_threshold_inverts_llr(self):
        for h in (20, 30, 50):
            for boundary in (R.BOUNDARY_A, R.BOUNDARY_B):
                cum = cum_threshold(25.0, 100.0, h, boundary)
                self.assertAlmostEqual(
                    log_likelihood_ratio(25.0, 100.0, h, cum),
                    boundary, places=10)

    def test_known_value_and_ordering(self):
        # cum_B(n=20) = 250 - ln(19)*10000/25 = 250 - 400*ln(19)
        self.assertAlmostEqual(
            cum_threshold(25.0, 100.0, 20, R.BOUNDARY_B),
            250.0 - 400.0 * math.log(19))
        self.assertLess(cum_threshold(25.0, 100.0, 30, R.BOUNDARY_B),
                        cum_threshold(25.0, 100.0, 30, R.BOUNDARY_A))

    def test_zero_mu_none(self):
        self.assertIsNone(cum_threshold(0.0, 100.0, 30, R.BOUNDARY_B))


class TestAnalyze(unittest.TestCase):
    def test_small_mu_book_passes_gate_inconclusive(self):
        # Small mu relative to sigma: the forward hole is not yet
        # decisive against H1 (LLR stays above B) — "continue",
        # not vindication. With mu~5, sigma~60, LLR ~ -1.7.
        rng = np.random.default_rng(3)
        x = rng.normal(5, 60, 400)
        a = analyze(frame(x.tolist()))
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertGreater(a["sprt"]["llr"], R.BOUNDARY_B)
        self.assertEqual(a["sprt"]["decision"], "continue")
        self.assertEqual(set(a["sprt"]["horizons"]), {"20", "30", "50"})

    def test_large_mu_book_fails_gate_decisive(self):
        # Large mu, small sigma: forward losses are decisive
        # against H1 (expectancy = mu); LLR << B. A bigger claimed
        # edge is falsified faster by the same forward hole.
        rng = np.random.default_rng(3)
        x = rng.normal(80, 60, 200)
        a = analyze(frame(x.tolist()))
        self.assertFalse(a["gate"]["passes"], a["gate"])
        self.assertLessEqual(a["sprt"]["llr"], R.BOUNDARY_B)
        self.assertEqual(a["sprt"]["decision"], "accept_h0")

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([500.0, 400.0] * 5))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_by_underlying_split(self):
        a = analyze(frame([100.0, -10.0, 50.0, -60.0] * 10,
                          underlying=["dow", "dow", "hammer", "hammer"] * 10))
        self.assertEqual(set(a["by_underlying"]), {"dow", "hammer"})
        self.assertEqual(a["by_underlying"]["dow"]["trades"], 20)


if __name__ == "__main__":
    unittest.main()
