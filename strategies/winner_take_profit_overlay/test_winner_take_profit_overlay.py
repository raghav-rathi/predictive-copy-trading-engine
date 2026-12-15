"""Unit tests for winner_take_profit_overlay (synthetic, no network)."""
import unittest

import pandas as pd

from strategies.winner_take_profit_overlay.take_profit import (
    analyze, apply_overlay)

H = 3_600_000


def _bars(highs, lows=None):
    n = len(highs)
    lows = lows or [99.0] * n
    return {"BTC": pd.DataFrame({
        "t": [i * H for i in range(n)], "o": [100.0] * n,
        "h": highs, "l": lows, "c": [100.0] * n, "v": [1.0] * n})}


def _trade(side="long", entry_i=0, exit_i=4, net=-20.0, gross=-18.0):
    return pd.DataFrame([{
        "underlying": "hammer", "coin": "BTC", "side": side,
        "entry_t": entry_i * H, "exit_t": exit_i * H,
        "exit_reason": "stop", "entry_px": 100.0, "qty": 10.0,
        "gross_pnl": gross, "net_pnl": net, "fees_usd": 2.0}])


class TestOverlay(unittest.TestCase):
    def test_long_tp_fill_before_exit(self):
        # +60bp high on bar 2, exit bar 4: 50bp TP fills.
        bars = _bars([100.1, 100.2, 100.6, 100.1, 100.1])
        ov = apply_overlay(_trade(), bars, 50.0)
        self.assertTrue(bool(ov["tp_filled"].iloc[0]))
        # gross = 50bp of $1000 notional = $5; net = 5 - 2 fees.
        self.assertAlmostEqual(ov["net_pnl"].iloc[0], 3.0)
        self.assertEqual(ov["exit_t"].iloc[0], 2 * H)
        self.assertEqual(ov["exit_reason"].iloc[0], "take_profit")

    def test_tp_on_exit_bar_not_filled(self):
        bars = _bars([100.1, 100.1, 100.1, 100.1, 100.9])
        ov = apply_overlay(_trade(), bars, 50.0)
        self.assertFalse(bool(ov["tp_filled"].iloc[0]))
        self.assertAlmostEqual(ov["net_pnl"].iloc[0], -20.0)

    def test_short_tp_fill(self):
        bars = _bars([100.1] * 5, lows=[99.9, 99.3, 99.9, 99.9, 99.9])
        ov = apply_overlay(_trade(side="short"), bars, 50.0)
        self.assertTrue(bool(ov["tp_filled"].iloc[0]))
        self.assertAlmostEqual(ov["net_pnl"].iloc[0], 3.0)

    def test_no_tp_no_change_and_count_fixed(self):
        bars = _bars([100.1] * 5)
        ov = apply_overlay(_trade(), bars, 50.0)
        self.assertEqual(len(ov), 1)
        self.assertAlmostEqual(ov["net_pnl"].iloc[0], -20.0)

    def test_same_bar_entry_exit_never_fills(self):
        bars = _bars([101.0] * 5)
        ov = apply_overlay(_trade(entry_i=2, exit_i=2), bars, 50.0)
        self.assertFalse(bool(ov["tp_filled"].iloc[0]))

    def test_analyze_gate_and_counts(self):
        # 60 identical losers rescued by 50bp TP: gate should pass.
        trades = pd.concat([_trade() for _ in range(60)],
                           ignore_index=True)
        bars = _bars([100.1, 100.6, 100.1, 100.1, 100.1])
        a = analyze(trades, bars)
        cell = a["cells"][0]
        self.assertEqual(cell["trades_altered"], 60)
        self.assertEqual(cell["losers_rescued"], 60)
        self.assertTrue(a["gate"]["passes"])

    def test_analyze_empty_fails_closed(self):
        self.assertFalse(analyze(_trade().iloc[0:0],
                                 _bars([100.0]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
