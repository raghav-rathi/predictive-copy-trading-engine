"""Tests for winner_bootstrap (batch 63). No network, no candles."""

import unittest

import numpy as np

from strategies.winner_bootstrap import bootstrap as bs
from strategies.winner_bootstrap import risk as boot_risk

DAY = 24 * 3600 * 1000


class TestObservedStats(unittest.TestCase):
    def test_basic_stats(self):
        s = bs.observed_stats([100.0, -50.0, 200.0, -50.0])
        self.assertEqual(s["n_trades"], 4)
        self.assertAlmostEqual(s["net_usd"], 200.0)
        self.assertAlmostEqual(s["expectancy_usd"], 50.0)
        self.assertAlmostEqual(s["win_rate"], 0.5)
        self.assertAlmostEqual(s["profit_factor"], 3.0)
        self.assertAlmostEqual(s["median_usd"], 25.0)

    def test_empty_and_nonfinite(self):
        self.assertEqual(bs.observed_stats([])["n_trades"], 0)
        s = bs.observed_stats([10.0, np.nan, np.inf, -5.0])
        self.assertEqual(s["n_trades"], 2)
        self.assertAlmostEqual(s["net_usd"], 5.0)


class TestIidBootstrap(unittest.TestCase):
    def test_deterministic_under_seed(self):
        x = np.random.default_rng(7).normal(30, 200, size=300)
        a = bs.iid_bootstrap(x, n_draws=2000, seed=123)
        b = bs.iid_bootstrap(x, n_draws=2000, seed=123)
        self.assertEqual(a, b)

    def test_constant_sample_degenerate_ci(self):
        r = bs.iid_bootstrap([25.0] * 50, n_draws=500, seed=1)
        self.assertEqual(r["expectancy_ci95_usd"], [25.0, 25.0])
        self.assertEqual(r["net_ci95_usd"], [1250.0, 1250.0])
        self.assertEqual(r["p_expectancy_le_0"], 0.0)
        self.assertAlmostEqual(r["expectancy_se_usd"], 0.0)

    def test_strong_positive_edge_ci_excludes_zero(self):
        x = np.random.default_rng(3).normal(100, 100, size=400)
        r = bs.iid_bootstrap(x, n_draws=4000, seed=9)
        self.assertGreater(r["expectancy_ci95_usd"][0], 0)
        self.assertLess(r["p_expectancy_le_0"], 0.01)
        # Net CI is expectancy CI scaled by n.
        self.assertAlmostEqual(r["net_ci95_usd"][0],
                               r["expectancy_ci95_usd"][0] * 400)

    def test_zero_edge_ci_straddles_zero(self):
        half = np.random.default_rng(4).normal(0, 200, size=150)
        x = np.concatenate([half, -half])  # exactly zero mean by construction
        r = bs.iid_bootstrap(x, n_draws=4000, seed=9)
        lo, hi = r["expectancy_ci95_usd"]
        self.assertLess(lo, 0)
        self.assertGreater(hi, 0)
        self.assertGreater(r["p_expectancy_le_0"], 0.2)

    def test_ci90_inside_ci95_and_se_positive(self):
        x = np.random.default_rng(5).normal(20, 300, size=200)
        r = bs.iid_bootstrap(x, n_draws=4000, seed=9)
        self.assertGreaterEqual(r["expectancy_ci90_usd"][0],
                                r["expectancy_ci95_usd"][0])
        self.assertLessEqual(r["expectancy_ci90_usd"][1],
                             r["expectancy_ci95_usd"][1])
        self.assertGreater(r["expectancy_se_usd"], 0)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            bs.iid_bootstrap([], n_draws=10)


class TestWeekFloor(unittest.TestCase):
    def test_monday_floor(self):
        # 2026-12-07 is a Monday; 2026-12-12 (Sat) floors to it.
        mon = np.datetime64("2026-12-07T00:00:00").astype("datetime64[ms]").astype(np.int64)
        sat = np.datetime64("2026-12-12T13:00:00").astype("datetime64[ms]").astype(np.int64)
        sun = np.datetime64("2026-12-13T23:00:00").astype("datetime64[ms]").astype(np.int64)
        nxt = np.datetime64("2026-12-14T00:00:00").astype("datetime64[ms]").astype(np.int64)
        out = bs.week_floor_ms([mon, sat, sun, nxt])
        self.assertEqual(list(out), [mon, mon, mon, nxt])

    def test_floor_idempotent_and_within_week(self):
        t = np.arange(0, 60) * DAY + 12345
        floored = bs.week_floor_ms(t)
        self.assertTrue((bs.week_floor_ms(floored) == floored).all())
        self.assertTrue(((t - floored) >= 0).all())
        self.assertTrue(((t - floored) < bs.WEEK_MS).all())


class TestBlockBootstrap(unittest.TestCase):
    def _clustered(self):
        # 20 weeks x 10 trades; week effect dominates trade noise.
        rng = np.random.default_rng(11)
        pnls, times = [], []
        base = np.datetime64("2026-03-16T00:00:00").astype("datetime64[ms]").astype(np.int64)
        for w in range(20):
            effect = rng.normal(0, 100)
            for j in range(10):
                pnls.append(effect + rng.normal(0, 5))
                times.append(base + w * bs.WEEK_MS + j * 3600_000)
        return np.array(pnls), np.array(times)

    def test_deterministic_and_week_counts(self):
        x, t = self._clustered()
        a = bs.block_bootstrap(x, t, n_draws=1000, seed=42)
        b = bs.block_bootstrap(x, t, n_draws=1000, seed=42)
        self.assertEqual(a, b)
        self.assertEqual(a["n_weeks"], 20)
        self.assertAlmostEqual(a["trades_per_week_mean"], 10.0)

    def test_block_se_exceeds_iid_se_under_clustering(self):
        x, t = self._clustered()
        blk = bs.block_bootstrap(x, t, n_draws=4000, seed=42)
        iid = bs.iid_bootstrap(x, n_draws=4000, seed=42)
        self.assertGreater(blk["expectancy_se_usd"], iid["expectancy_se_usd"])

    def test_single_week_degenerate(self):
        t = np.arange(5) * 3600_000  # all in epoch week of Thu 1970-01-01
        r = bs.block_bootstrap([10.0, 20.0, 30.0, 40.0, 50.0], t,
                               n_draws=200, seed=1)
        self.assertEqual(r["n_weeks"], 1)
        self.assertEqual(r["expectancy_ci95_usd"], [30.0, 30.0])

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            bs.block_bootstrap([], [], n_draws=10)


class TestGateAndRisk(unittest.TestCase):
    def test_gate_pass_and_fail(self):
        ok = {"expectancy_ci95_usd": [1.0, 50.0], "p_expectancy_le_0": 0.01}
        bad = {"expectancy_ci95_usd": [-1.0, 50.0], "p_expectancy_le_0": 0.04}
        self.assertTrue(bs.evaluate_gate(ok)["passes"])
        self.assertFalse(bs.evaluate_gate(bad)["passes"])

    def test_haircut_is_9bp_round_trip(self):
        for cfg in (boot_risk.RISK_DOWE_HAIRCUT, boot_risk.RISK_HAMMER_HAIRCUT):
            self.assertAlmostEqual(2 * (cfg.fee_rate + cfg.slippage_rate), 0.0009)

    def test_window_and_draws_fixed(self):
        self.assertEqual(bs.START_MS, 1773525600000)
        self.assertEqual(bs.END_MS, 1797084000000)
        self.assertGreaterEqual(bs.N_IID_DRAWS, 10_000)
        self.assertGreaterEqual(bs.N_BLOCK_DRAWS, 10_000)


if __name__ == "__main__":
    unittest.main()
