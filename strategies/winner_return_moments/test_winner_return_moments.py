"""Unit tests for winner_return_moments (synthetic, no network)."""
import math
import unittest

import pandas as pd

from strategies.winner_return_moments.moments import analyze, distribution


def _trades(pnls, underlying="hammer"):
    return pd.DataFrame([{
        "underlying": underlying, "coin": "BTC", "side": "long",
        "entry_t": i * 3_600_000, "exit_t": (i + 1) * 3_600_000,
        "exit_reason": "signal", "entry_px": 100.0, "qty": 100.0,
        "net_pnl": float(p), "gross_pnl": float(p) + 9.0,
        "fees_usd": 9.0} for i, p in enumerate(pnls)])


class TestMoments(unittest.TestCase):
    def test_symmetric_zero_skew(self):
        d = distribution([-10.0, 0.0, 10.0])
        self.assertAlmostEqual(d["mean_expectancy"], 0.0)
        self.assertAlmostEqual(d["median"], 0.0)
        self.assertAlmostEqual(d["skew"], 0.0)
        self.assertAlmostEqual(d["std_sample"], 10.0)
        # m4/m2^2 = (20000/3)/(200/3)^2 = 1.5 -> excess -1.5
        self.assertAlmostEqual(d["excess_kurtosis"], -1.5)

    def test_right_tail_positive_skew_and_top_decile(self):
        d = distribution([1.0] * 9 + [91.0])
        self.assertGreater(d["skew"], 0)
        self.assertEqual(d["top_decile_trades"], 1)  # ceil(0.1*10)
        self.assertAlmostEqual(d["top_decile_sum"], 91.0)
        self.assertAlmostEqual(d["top_decile_share_of_net"], 0.91)

    def test_quantiles_and_extremes(self):
        d = distribution(list(range(101)))  # 0..100
        self.assertAlmostEqual(d["quantiles"]["q1"], 1.0)
        self.assertAlmostEqual(d["quantiles"]["q25"], 25.0)
        self.assertAlmostEqual(d["quantiles"]["q99"], 99.0)
        self.assertEqual(d["worst"], 0.0)
        self.assertEqual(d["best"], 100.0)
        self.assertAlmostEqual(d["win_rate"], 100 / 101)

    def test_gate_passes_bounded_left_tail(self):
        a = analyze(_trades([-10.0] * 5 + [30.0] * 5))  # mean 10, skew 0
        self.assertTrue(a["gate"]["worst_trade_passes"])
        self.assertTrue(a["gate"]["passes"])

    def test_gate_fails_deep_worst_trade(self):
        a = analyze(_trades([-1000.0] + [20.0] * 99))  # mean ~9.7
        self.assertFalse(a["gate"]["worst_trade_passes"])
        self.assertFalse(a["gate"]["passes"])

    def test_gate_fails_left_skew(self):
        a = analyze(_trades([-91.0] + [10.0] * 9))
        self.assertLess(a["gate"]["skew"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_net_bp_on_notional(self):
        # notional $10k, net $100 -> +100bp
        a = analyze(_trades([100.0, -50.0]))
        bp = a["net_bp_on_notional"]
        self.assertEqual(bp["trades_with_notional"], 2)
        self.assertAlmostEqual(bp["best"], 100.0)
        self.assertAlmostEqual(bp["worst"], -50.0)
        self.assertAlmostEqual(a["best_trade"]["net_bp"], 100.0)

    def test_empty_fails_closed(self):
        self.assertFalse(analyze(_trades([]))["gate"]["passes"])
        self.assertEqual(distribution([])["n"], 0)

    def test_single_trade(self):
        d = distribution([5.0])
        self.assertEqual(d["std_sample"], 0.0)
        self.assertEqual(d["skew"], 0.0)
        self.assertTrue(math.isfinite(d["excess_kurtosis"]))


if __name__ == "__main__":
    unittest.main()
