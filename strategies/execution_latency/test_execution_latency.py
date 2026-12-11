"""Synthetic tests for execution_latency. No network (the probe is
never called), no candle cache reads except via temp files."""

import csv
import math
import os
import tempfile
import unittest

from strategies.execution_latency import latency_core as LC
from strategies.execution_latency import risk as RK


class TestPercentile(unittest.TestCase):
    def test_median_p90_p99(self):
        s = list(range(1, 101))  # 1..100
        self.assertEqual(LC.percentile(s, 50), 50.5)
        self.assertAlmostEqual(LC.percentile(s, 90), 90.1)
        self.assertAlmostEqual(LC.percentile(s, 99), 99.01)
        self.assertEqual(LC.percentile(s, 0), 1.0)
        self.assertEqual(LC.percentile(s, 100), 100.0)

    def test_single_and_empty(self):
        self.assertEqual(LC.percentile([42.0], 99), 42.0)
        with self.assertRaises(ValueError):
            LC.percentile([], 50)
        with self.assertRaises(ValueError):
            LC.percentile([1.0], 101)


class TestSummarizeRtt(unittest.TestCase):
    def test_summary_fields(self):
        samples = [700.0] + [200.0] * 29  # cold first, warm rest
        out = LC.summarize_rtt(samples, failures=2)
        self.assertEqual(out["n_samples"], 30)
        self.assertEqual(out["failures"], 2)
        self.assertEqual(out["median_ms"], 200.0)
        self.assertEqual(out["median_warm_ms"], 200.0)
        self.assertEqual(out["cold_first_ms"], 700.0)
        self.assertEqual(out["max_ms"], 700.0)
        self.assertGreater(out["p99_ms"], 200.0)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            LC.summarize_rtt([])


class TestDelayCost(unittest.TestCase):
    def test_brownian_scaling(self):
        # 1h range 120bp -> 1s cost = 120*0.5/60 = 1bp exactly.
        self.assertAlmostEqual(LC.delay_cost_bp(120.0, 1.0), 1.0)
        # Quadrupling delay doubles cost (sqrt scaling).
        self.assertAlmostEqual(LC.delay_cost_bp(120.0, 4.0),
                               2 * LC.delay_cost_bp(120.0, 1.0))
        self.assertEqual(LC.delay_cost_bp(120.0, 0.0), 0.0)
        # Full hour: half the range (E|move| vs E[range] identity).
        self.assertAlmostEqual(LC.delay_cost_bp(120.0, 3600.0), 60.0)

    def test_negative_raises(self):
        with self.assertRaises(ValueError):
            LC.delay_cost_bp(-1.0, 1.0)
        with self.assertRaises(ValueError):
            LC.delay_cost_bp(10.0, -1.0)

    def test_range_stats(self):
        rows = [{"h": 101.0, "l": 99.0},   # 200bp on mid 100
                {"h": 100.5, "l": 99.5}]   # 100bp
        out = LC.range_stats_bp(rows)
        self.assertEqual(out["bars"], 2)
        self.assertAlmostEqual(out["median_range_bp"], 150.0)
        with self.assertRaises(ValueError):
            LC.range_stats_bp([])


class TestGate(unittest.TestCase):
    def test_pass_fail_pending(self):
        self.assertEqual(RK.evaluate_gate(250.0, 0.9)["status"], "PASS")
        self.assertTrue(RK.evaluate_gate(250.0, 0.9)["pass"])
        self.assertEqual(RK.evaluate_gate(600.0, 0.9)["status"], "FAIL")
        self.assertEqual(RK.evaluate_gate(250.0, 3.5)["status"], "FAIL")
        # Boundary is strict (<): exactly 500ms / 3bp fails.
        self.assertEqual(RK.evaluate_gate(500.0, 1.0)["status"], "FAIL")
        self.assertEqual(RK.evaluate_gate(250.0, 3.0)["status"], "FAIL")
        pending = RK.evaluate_gate(None, 0.9)
        self.assertEqual(pending["status"], "PENDING_NO_PROBE")
        self.assertIsNone(pending["pass"])


class TestOfflineBuild(unittest.TestCase):
    def _tmp_candles(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(lambda: [os.unlink(os.path.join(tmp, f))
                                 for f in os.listdir(tmp)])
        for coin in RK.COINS:
            with open(os.path.join(tmp, f"{coin}_1h.csv"), "w",
                      newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["t", "o", "h", "l", "c", "v"])
                for i in range(10):
                    w.writerow([RK.WINDOW_START_MS + i * 3_600_000,
                                100.0, 101.0, 99.0, 100.0, 1.0])
                # Out-of-window row must be excluded.
                w.writerow([RK.WINDOW_END_MS, 100.0, 200.0, 50.0,
                            100.0, 1.0])
        return tmp

    def test_offline_results_gate_pending(self):
        tmp = self._tmp_candles()
        res = LC.build_results(None, data_dir=tmp)
        self.assertIsNone(res["probe"])
        self.assertEqual(res["gate"]["status"], "PENDING_NO_PROBE")
        for coin in RK.COINS:
            c = res["delay_cost_model"]["per_coin"][coin]
            self.assertEqual(c["bars"], 10)
            self.assertAlmostEqual(c["median_range_bp"], 200.0)
            self.assertAlmostEqual(c["delay_cost_bp"]["1s"],
                                   200.0 * 0.5 / 60.0)
        self.assertAlmostEqual(
            res["delay_cost_model"]["worst_1s_cost_bp"], 200.0 / 120.0)

    def test_probe_min_samples_guard(self):
        # Raises before any network call.
        with self.assertRaises(ValueError):
            LC.probe_rtt(n_samples=RK.MIN_SAMPLES - 1)

    def test_delay_costs_monotone_in_delay(self):
        tmp = self._tmp_candles()
        res = LC.build_results({"median_ms": 100.0}, data_dir=tmp)
        costs = res["delay_cost_model"]["per_coin"]["BTC"]["delay_cost_bp"]
        vals = [costs[f"{d:g}s"] for d in RK.DELAYS_S]
        self.assertEqual(vals, sorted(vals))
        self.assertEqual(res["gate"]["status"], "PASS")
        self.assertTrue(math.isfinite(vals[-1]))


if __name__ == "__main__":
    unittest.main()
