"""Synthetic tests for winner_jarque_bera_normality. No cache/network."""

import math
import unittest

import numpy as np
import pandas as pd

from strategies.winner_jarque_bera_normality import risk as R
from strategies.winner_jarque_bera_normality.jarque_bera_normality import (
    analyze, beyond_sigma_share, hill_tail, moments_jb)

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


class TestMomentsJB(unittest.TestCase):
    def test_known_symmetric_sample(self):
        # x = [-2,-1,0,1,2]: mean 0, m2=2, skew 0, m4=34/5=6.8,
        # excess kurt = 6.8/4-3 = -1.3, JB = 5/6*(1.69/4).
        s = moments_jb(np.array([-2.0, -1.0, 0.0, 1.0, 2.0]))
        self.assertAlmostEqual(s["mean_usd"], 0.0)
        self.assertAlmostEqual(s["sd_usd"], math.sqrt(2.0))
        self.assertAlmostEqual(s["skewness"], 0.0)
        self.assertAlmostEqual(s["excess_kurtosis"], -1.3)
        jb = 5.0 / 6.0 * (1.69 / 4.0)
        self.assertAlmostEqual(s["jarque_bera"], jb)
        self.assertAlmostEqual(s["jb_p_value"], math.exp(-jb / 2.0))

    def test_normal_sample_not_rejected(self):
        rng = np.random.default_rng(11)
        s = moments_jb(rng.normal(25.0, 175.0, 2000))
        self.assertLess(abs(s["skewness"]), 0.2)
        self.assertLess(abs(s["excess_kurtosis"]), 0.4)
        self.assertGreater(s["jb_p_value"], 0.05)

    def test_heavy_tailed_sample_rejected(self):
        rng = np.random.default_rng(11)
        x = rng.standard_t(3, 2000) * 50.0
        s = moments_jb(x)
        self.assertGreater(s["excess_kurtosis"], 1.0)
        self.assertLess(s["jb_p_value"], 0.05)

    def test_skew_sign(self):
        x = np.array([0.0] * 90 + [100.0] * 10)
        self.assertGreater(moments_jb(x)["skewness"], 0.0)
        self.assertLess(moments_jb(-x)["skewness"], 0.0)

    def test_empty_and_constant(self):
        self.assertIsNone(moments_jb(np.array([]))["jarque_bera"])
        s = moments_jb(np.array([5.0] * 40))
        self.assertEqual(s["jarque_bera"], 0.0)
        self.assertEqual(s["jb_p_value"], 1.0)


class TestHillTail(unittest.TestCase):
    def test_pareto_alpha_recovered(self):
        # Pareto(alpha=2.5): tail index should come back near 2.5.
        rng = np.random.default_rng(5)
        y = (1.0 - rng.random(20000)) ** (-1.0 / 2.5)
        h = hill_tail(y)
        self.assertEqual(h["k"], 2000)
        self.assertAlmostEqual(h["hill_alpha"], 2.5, delta=0.35)

    def test_k_is_top_10_percent(self):
        h = hill_tail(np.arange(1.0, 154.0))  # m=153 -> k=15
        self.assertEqual(h["tail_values"], 153)
        self.assertEqual(h["k"], 15)
        # threshold = 16th largest of 1..153 = 138
        self.assertEqual(h["threshold_usd"], 138.0)
        self.assertGreater(h["hill_alpha"], 0.0)

    def test_too_few_values(self):
        h = hill_tail(np.array([10.0, 5.0, 1.0]))  # k=0
        self.assertIsNone(h["hill_alpha"])
        self.assertIsNone(hill_tail(np.array([]))["hill_alpha"])


class TestBeyondSigma(unittest.TestCase):
    def test_known_shares(self):
        # 96 zeros + 2 at +300 + 2 at -100: mean=4, sd=~45.2,
        # hi~94.4 (the +300s), lo~-86.4 (the -100s); net=400.
        x = np.array([0.0] * 96 + [300.0, 300.0, -100.0, -100.0])
        t = beyond_sigma_share(x)
        self.assertEqual(t["n_above"], 2)
        self.assertEqual(t["n_below"], 2)
        self.assertAlmostEqual(t["share_of_net_above"], 600.0 / 400.0)
        self.assertAlmostEqual(t["share_of_net_below"], -200.0 / 400.0)
        self.assertAlmostEqual(t["share_of_net_beyond"], 1.0)

    def test_empty_and_zero_net(self):
        self.assertIsNone(beyond_sigma_share(np.array([]))
                          ["share_of_net_beyond"])
        t = beyond_sigma_share(np.array([100.0, -100.0] * 20))
        self.assertIsNone(t["share_of_net_beyond"])


class TestAnalyze(unittest.TestCase):
    def test_normal_book_passes_gate(self):
        rng = np.random.default_rng(11)
        a = analyze(frame(rng.normal(25.0, 175.0, 2000).tolist()))
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_heavy_tailed_book_fails_gate(self):
        rng = np.random.default_rng(11)
        x = rng.standard_t(3, 2000) * 50.0 + 25.0
        a = analyze(frame(x.tolist()))
        self.assertFalse(a["gate"]["passes"], a["gate"])
        self.assertLessEqual(a["gate"]["jb_p_value"],
                             R.GATE_MIN_JB_P_VALUE)

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([5.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_by_underlying_split(self):
        a = analyze(frame([100.0, -10.0, 50.0, -60.0] * 10,
                          underlying=["dow", "dow", "hammer", "hammer"] * 10))
        self.assertEqual(set(a["by_underlying"]), {"dow", "hammer"})
        self.assertEqual(a["by_underlying"]["dow"]["trades"], 20)


if __name__ == "__main__":
    unittest.main()
