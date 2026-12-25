"""Synthetic tests for winner_forward_power. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_forward_power import risk as R
from strategies.winner_forward_power.forward_power import (
    analyze, bootstrap_recovery, detection_power, required_avg_usd)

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


class TestRequiredAvg(unittest.TestCase):
    def test_known_values(self):
        self.assertAlmostEqual(required_avg_usd(20), 1077.5529279914706 / 5)
        self.assertAlmostEqual(required_avg_usd(30), 1077.5529279914706 / 15)
        self.assertAlmostEqual(required_avg_usd(50), 1077.5529279914706 / 35)

    def test_bad_horizon_raises(self):
        with self.assertRaises(ValueError):
            required_avg_usd(15)


class TestBootstrap(unittest.TestCase):
    def test_constant_positive_always_recovers_eventually(self):
        b = bootstrap_recovery(np.array([100.0] * 50), n_paths=2000)
        # +$100/trade: by n=30 (15 more) cum = +422.45 always.
        self.assertEqual(
            b["horizons"]["30"]["p_recover_cum_positive"], 1.0)
        # by n=20 (5 more) cum = -577.55 always.
        self.assertEqual(
            b["horizons"]["20"]["p_recover_cum_positive"], 0.0)
        self.assertAlmostEqual(b["horizons"]["30"]["median_cum_usd"],
                               -1077.5529279914706 + 1500.0)

    def test_constant_negative_never_recovers(self):
        b = bootstrap_recovery(np.array([-10.0] * 50), n_paths=2000)
        for h in ("20", "30", "50"):
            self.assertEqual(
                b["horizons"][h]["p_recover_cum_positive"], 0.0)
        self.assertEqual(b["p_ever_positive_by_max_horizon"], 0.0)

    def test_seeded_reproducible_and_monotone_horizon(self):
        rng = np.random.default_rng(7)
        x = rng.normal(26.0, 90.0, 363)
        a = bootstrap_recovery(x, n_paths=5000)
        b = bootstrap_recovery(x, n_paths=5000)
        self.assertEqual(a, b)
        ps = [a["horizons"][h]["p_recover_cum_positive"]
              for h in ("20", "30", "50")]
        self.assertTrue(ps[0] <= ps[1] <= ps[2], ps)
        self.assertGreaterEqual(a["p_ever_positive_by_max_horizon"], ps[2])

    def test_empty(self):
        self.assertEqual(bootstrap_recovery(np.array([]))["paths"], 0)


class TestPower(unittest.TestCase):
    def test_strong_book_high_power(self):
        rng = np.random.default_rng(3)
        x = rng.normal(60, 50, 200)
        pw = detection_power(x, n_paths=5000)
        self.assertGreater(pw["p_mean_positive"], 0.99)
        self.assertGreater(pw["p_t_detect"], 0.95)

    def test_zero_mean_low_power(self):
        rng = np.random.default_rng(3)
        x = rng.normal(0, 90, 200)
        pw = detection_power(x, n_paths=5000)
        self.assertLess(pw["p_t_detect"], 0.15)
        self.assertLess(pw["p_t_detect"], pw["p_mean_positive"])


class TestAnalyze(unittest.TestCase):
    def test_strong_book_passes_gate(self):
        rng = np.random.default_rng(3)
        x = rng.normal(80, 60, 200)
        a = analyze(frame(x.tolist()))
        self.assertTrue(a["gate"]["passes"], a["gate"])

    def test_weak_book_fails_gate(self):
        rng = np.random.default_rng(3)
        x = rng.normal(0, 60, 200)
        a = analyze(frame(x.tolist()))
        self.assertFalse(a["gate"]["passes"], a["gate"])
        self.assertLess(a["gate"]["p_recover_by_n30"],
                        R.GATE_MIN_P_RECOVER)

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([500.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_by_underlying_split(self):
        a = analyze(frame([100.0, -10.0, 50.0, -60.0] * 10,
                          underlying=["dow", "dow", "hammer", "hammer"] * 10))
        self.assertEqual(set(a["by_underlying"]), {"dow", "hammer"})
        self.assertEqual(a["by_underlying"]["dow"]["trades"], 20)


if __name__ == "__main__":
    unittest.main()
