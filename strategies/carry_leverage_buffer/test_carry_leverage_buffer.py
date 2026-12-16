"""Unit tests for carry_leverage_buffer (synthetic, no network)."""
import unittest

import numpy as np

from strategies.carry_leverage_buffer import risk as R
from strategies.carry_leverage_buffer.leverage import (
    analyze, liquidation_distance, required_margin_fraction,
    worst_adverse_move)

H = R.HOUR_MS
N = int((R.WINDOW_END_MS - R.WINDOW_START_MS) / H)


def _candles(closes, highs=None):
    closes = np.asarray(closes, dtype=float)
    t = R.WINDOW_START_MS + np.arange(len(closes), dtype=np.int64) * H
    return t, closes, closes.copy() if highs is None else np.asarray(highs, float)


def _funding(rate=1e-5, n=N):
    t = R.WINDOW_START_MS + np.arange(n, dtype=np.int64) * H
    return t, np.full(n, float(rate))


def _calm(n=N, drift=0.0):
    return 100.0 * np.exp(drift * np.arange(n))


class TestLeverageBuffer(unittest.TestCase):
    def test_liquidation_distances(self):
        self.assertAlmostEqual(liquidation_distance(1.0), 0.995)
        self.assertAlmostEqual(liquidation_distance(2.0), 0.495)
        self.assertAlmostEqual(liquidation_distance(3.0), 1 / 3 - 0.005)

    def test_required_margin(self):
        # Worst move 20% consuming <50% of margin needs >40% margin.
        self.assertAlmostEqual(required_margin_fraction(0.20), 0.40)
        self.assertAlmostEqual(required_margin_fraction(0.20, 0.25), 0.80)

    def test_worst_move_exact(self):
        closes = _calm()
        closes[1000] = 100.0
        closes[1000 + 168] = 130.0  # +30% over exactly 168h
        w = worst_adverse_move(*_candles(closes)[:2])
        self.assertAlmostEqual(w["worst_move"], 0.30, places=6)
        self.assertEqual(w["start_close"], 100.0)
        self.assertEqual(w["end_close"], 130.0)

    def test_calm_market_passes_gate(self):
        candles = {c: _candles(_calm(drift=1e-5)) for c in R.COINS}
        funding = {c: _funding() for c in R.COINS}
        a = analyze(candles, funding)
        self.assertTrue(a["gate"]["passes"])
        self.assertEqual(a["gate"]["coins_passing"], list(R.COINS))

    def test_violent_rally_fails_gate(self):
        closes = _calm()
        closes[2000 + 168] = 160.0  # +60% in 7d: 49.5% < 2*60%
        candles = {c: _candles(closes) for c in R.COINS}
        a = analyze(candles, {c: _funding() for c in R.COINS})
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["coins_passing"], [])
        row = a["per_coin"]["BTC"]["liquidation"]["2x"]
        self.assertFalse(row["survives_worst_move"])
        self.assertGreater(row["worst_move_margin_consumption"], 1.0)

    def test_funding_return_on_margin(self):
        candles = {c: _candles(_calm()) for c in R.COINS}
        a = analyze(candles, {c: _funding(1e-5) for c in R.COINS})
        m = a["per_coin"]["BTC"]
        # Gross 8.76% APR; net @2% drag slightly below 6.76%
        # (11bp once amortised). Return on 2x margin doubles it;
        # total capital (spot + half-notional margin) divides by 1.5.
        self.assertAlmostEqual(m["funding"]["gross_apr_pct"], 8.76, places=2)
        self.assertLess(m["net_apr_pct_at_gate_drag"], 6.76)
        self.assertGreater(m["net_apr_pct_at_gate_drag"], 6.5)
        self.assertAlmostEqual(m["return_on_margin_at_2x_pct"],
                               2 * m["net_apr_pct_at_gate_drag"])
        self.assertAlmostEqual(m["return_on_total_capital_at_2x_pct"],
                               m["net_apr_pct_at_gate_drag"] / 1.5)

    def test_gap_breaks_pairs(self):
        t, closes, highs = _candles(_calm(drift=1e-5))
        keep = np.ones(N, dtype=bool)
        keep[500:600] = False
        w = worst_adverse_move(t[keep], closes[keep])
        # 100 pairs start in the hole, 100 end in it (disjoint).
        self.assertEqual(w["pairs"], N - 168 - 200)

    def test_high_sensitivity_exceeds_close_move(self):
        closes = _calm()
        highs = closes.copy()
        highs[1000 + 84] = 140.0  # intraperiod spike, closes calm
        w = worst_adverse_move(*_candles(closes, highs))
        self.assertAlmostEqual(w["worst_move"], 0.0, places=9)
        self.assertAlmostEqual(
            w["worst_intraperiod_high_move_pct"], 40.0, places=6)


if __name__ == "__main__":
    unittest.main()
