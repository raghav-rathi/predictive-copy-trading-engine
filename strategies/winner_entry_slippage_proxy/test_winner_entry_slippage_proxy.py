"""Synthetic tests for winner_entry_slippage_proxy. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_entry_slippage_proxy.slippage_proxy import (
    adverse_bp, analyze, trade_slippage)

H = 3_600_000
T0 = 1773525600000


def candles(closes_opens):
    return {"BTC": pd.DataFrame({
        "t": [T0 + i * H for i in range(len(closes_opens))],
        "c": [c for c, _ in closes_opens],
        "o": [o for _, o in closes_opens]})}


def trades(rows):
    return pd.DataFrame(rows, columns=["underlying", "coin", "side",
                                       "entry_t", "net_pnl", "gross_pnl",
                                       "fees_usd"])


class TestSlippageProxy(unittest.TestCase):
    def test_adverse_signs(self):
        self.assertAlmostEqual(adverse_bp("long", 100.0, 101.0), 100.0)
        self.assertAlmostEqual(adverse_bp("short", 100.0, 101.0), -100.0)
        self.assertAlmostEqual(adverse_bp("short", 100.0, 99.0), 100.0)
        self.assertAlmostEqual(adverse_bp("long", 100.0, 100.0), 0.0)

    def test_calm_book_passes(self):
        bars = candles([(100.0, 100.0)] * 60)
        rows = [("hammer", "BTC", "long", T0 + i * H, 1.0, 2.0, 1.0)
                for i in range(50)]
        a = analyze(trades(rows), bars)
        self.assertTrue(a["gate"]["passes"])
        self.assertEqual(a["trades_with_next_bar"], 50)
        self.assertAlmostEqual(a["overall"]["mean_bp"], 0.0)

    def test_runaway_entries_fail(self):
        bars = candles([(100.0, 100.0), (100.0, 100.10)] * 30)
        rows = [("hammer", "BTC", "long", T0 + 2 * i * H, 1.0, 2.0, 1.0)
                for i in range(25)]
        a = analyze(trades(rows), bars)
        self.assertAlmostEqual(a["overall"]["mean_bp"], 10.0, places=6)
        self.assertFalse(a["gate"]["passes"])

    def test_last_bar_excluded_and_counted(self):
        bars = candles([(100.0, 100.0)] * 5)
        rows = [("hammer", "BTC", "long", T0 + 4 * H, 1.0, 2.0, 1.0)]
        a = analyze(trades(rows), bars)
        self.assertEqual(a["trades_excluded_no_next_bar"], 1)
        self.assertFalse(a["gate"]["passes"])

    def test_trade_slippage_labels(self):
        bars = candles([(100.0, 100.0), (100.0, 99.0)])
        rows = [("day_of_week_effect", "BTC", "short", T0, 1.0, 2.0, 1.0)]
        slip = trade_slippage(trades(rows), bars)
        self.assertAlmostEqual(slip.iloc[0]["adverse_bp"], 100.0)

    def test_empty(self):
        a = analyze(trades([]), candles([(100.0, 100.0)]))
        self.assertEqual(a["trades"], 0)
        self.assertFalse(a["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
