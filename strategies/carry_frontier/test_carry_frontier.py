"""Synthetic tests for carry_frontier. No cache, no network."""

import unittest

import numpy as np

from strategies.carry_frontier import frontier as F

H = F.HOUR_MS


def series(rates, start=0):
    rates = np.asarray(rates, dtype=float)
    return start + np.arange(len(rates), dtype=np.int64) * H, rates


class TestTrailingStats(unittest.TestCase):
    def test_no_lookahead_current_bar_excluded(self):
        # 720 flat hours then a huge spike: spike bar's own trailing
        # stats must not see the spike.
        rates = [0.0] * 720 + [1.0]
        t, r = series(rates)
        mean, pos = F.trailing_stats(t, r)
        self.assertTrue(np.isnan(mean[719]))
        self.assertEqual(mean[720], 0.0)
        self.assertEqual(pos[720], 0.0)

    def test_mean_and_pos_share(self):
        rates = [0.001] * 360 + [-0.001] * 360 + [0.0]
        t, r = series(rates)
        mean, pos = F.trailing_stats(t, r)
        self.assertAlmostEqual(mean[720], 0.0)
        self.assertAlmostEqual(pos[720], 0.5)

    def test_gap_invalidates_trailing_window(self):
        rates = [0.001] * 721
        t, r = series(rates)
        t[400:] += H  # one missing hour inside the trailing span
        mean, _ = F.trailing_stats(t, r)
        self.assertTrue(np.isnan(mean[720]))


class TestEpisodes(unittest.TestCase):
    def test_contiguous_and_gap_break(self):
        t, _ = series([0] * 6)
        dep = np.array([True, True, False, True, True, True])
        self.assertEqual(F.episodes(dep, t), [(0, 2), (3, 6)])
        t2 = t.copy(); t2[4:] += H
        dep2 = np.array([True, True, True, True, True, True])
        self.assertEqual(F.episodes(dep2, t2), [(0, 4), (4, 6)])

    def test_open_at_end_is_an_episode(self):
        t, _ = series([0] * 3)
        self.assertEqual(F.episodes(np.array([False, True, True]), t), [(1, 3)])


class TestEvaluateCell(unittest.TestCase):
    def _cell(self, rates, mean_apr, pos, thr=5.0, p=0.5, end_h=None):
        t, r = series(rates)
        end = (end_h if end_h is not None else len(rates)) * H
        return F.evaluate_cell(t, r, np.asarray(mean_apr, float),
                               np.asarray(pos, float), thr, p,
                               window_start_ms=0, window_end_ms=end)

    def test_strict_threshold_and_positivity(self):
        # Exactly at threshold / exactly at positivity: no deploy.
        cell = self._cell([0.001] * 10, [5.0] * 10, [0.9] * 10)
        self.assertEqual(cell["deployed_hours"], 0)
        cell = self._cell([0.001] * 10, [6.0] * 10, [0.5] * 10)
        self.assertEqual(cell["deployed_hours"], 0)
        cell = self._cell([0.001] * 10, [6.0] * 10, [0.51] * 10)
        self.assertEqual(cell["deployed_hours"], 10)

    def test_funding_cost_and_apr_denominators(self):
        # 24h deployed at 0.01%/h on $10k = $24 gross, 1 episode $11.
        cell = self._cell([0.0001] * 24, [9.0] * 24, [1.0] * 24, end_h=48)
        self.assertAlmostEqual(cell["gross_funding_usd"], 24.0)
        self.assertAlmostEqual(cell["episode_costs_usd"], 11.0)
        self.assertAlmostEqual(cell["net_usd"], 13.0)
        self.assertAlmostEqual(cell["deployed_days"], 1.0)
        # deployed APR annualises over 24h, total over the 48h window.
        self.assertAlmostEqual(cell["net_apr_deployed_pct"],
                               13 / 10000 * 8760 / 24 * 100)
        self.assertAlmostEqual(cell["net_apr_total_pct"],
                               13 / 10000 * 8760 / 48 * 100)

    def test_negative_funding_while_deployed_is_paid(self):
        cell = self._cell([-0.0001] * 24, [9.0] * 24, [1.0] * 24)
        self.assertAlmostEqual(cell["gross_funding_usd"], -24.0)
        self.assertAlmostEqual(cell["net_usd"], -35.0)

    def test_two_episodes_two_round_trips(self):
        mean = [9.0] * 10 + [0.0] * 10 + [9.0] * 10
        cell = self._cell([0.0001] * 30, mean, [1.0] * 30)
        self.assertEqual(cell["episodes"], 2)
        self.assertAlmostEqual(cell["episode_costs_usd"], 22.0)

    def test_window_filter(self):
        cell = self._cell([0.0001] * 30, [9.0] * 30, [1.0] * 30, end_h=10)
        self.assertEqual(cell["deployed_hours"], 10)


class TestGate(unittest.TestCase):
    def _scan_cell(self, dep_hours, rate, window_hours):
        rates = [rate] * window_hours
        mean = [9.0] * dep_hours + [0.0] * (window_hours - dep_hours)
        t, r = series(rates)
        return F.evaluate_cell(t, r, np.asarray(mean, float),
                               np.ones(window_hours), 5.0, 0.5,
                               window_start_ms=0,
                               window_end_ms=window_hours * H)

    def test_gate_needs_30_deployed_days(self):
        # Rich funding but only 29 days deployed: FAIL.
        cell = self._scan_cell(29 * 24, 0.001, 29 * 24)
        self.assertGreater(cell["net_apr_total_pct"], 4.5)
        self.assertFalse(cell["gate_pass"])

    def test_gate_pass_at_30_days_and_apr(self):
        cell = self._scan_cell(30 * 24, 0.0001, 30 * 24)
        self.assertTrue(cell["gate_pass"])

    def test_gate_fails_below_apr(self):
        cell = self._scan_cell(60 * 24, 0.00001, 365 * 24)
        self.assertLess(cell["net_apr_total_pct"], 4.5)
        self.assertFalse(cell["gate_pass"])


class TestScanCoin(unittest.TestCase):
    def test_grid_shape_and_warmup(self):
        n = 720 + 48
        t, r = series([0.0001] * n)  # 87.6% APR funding, always positive
        res = F.scan_coin("BTC", t, r, window_start_ms=0,
                          window_end_ms=n * H)
        self.assertEqual(len(res["cells"]), 18)
        self.assertEqual(res["eligible_hours"], 48)
        cell = res["cells"][0]  # 5% / 0.50
        self.assertEqual(cell["deployed_hours"], 48)
        self.assertEqual(cell["episodes"], 1)


if __name__ == "__main__":
    unittest.main()
