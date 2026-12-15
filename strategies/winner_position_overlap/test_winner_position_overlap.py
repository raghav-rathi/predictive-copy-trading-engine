"""Unit tests for winner_position_overlap (synthetic, no network)."""
import unittest

import pandas as pd

from strategies.winner_position_overlap import risk as R
from strategies.winner_position_overlap.overlap import analyze

H = 3_600_000


def _trade(entry_h, exit_h, net=10.0, coin="BTC",
           underlying="hammer", notional=10_000.0):
    return {"underlying": underlying, "coin": coin, "side": "long",
            "entry_t": R.START_MS + entry_h * H,
            "exit_t": R.START_MS + exit_h * H,
            "entry_px": 100.0, "qty": notional / 100.0,
            "exit_reason": "signal", "net_pnl": float(net),
            "gross_pnl": float(net) + 1.0, "fees_usd": 1.0}


def _analyze(rows, hours=100):
    return analyze(pd.DataFrame(rows), R.START_MS, R.START_MS + hours * H)


class TestOverlap(unittest.TestCase):
    def test_flat_and_single(self):
        a = _analyze([_trade(0, 10)])
        self.assertEqual(a["max_concurrency"], 1)
        self.assertAlmostEqual(a["time_share_flat"], 0.90)
        self.assertAlmostEqual(a["time_share_1"], 0.10)
        self.assertTrue(a["gate"]["passes"])

    def test_overlap_concurrency_and_exposure(self):
        a = _analyze([_trade(0, 10), _trade(5, 15, coin="ETH"),
                      _trade(6, 8, coin="HYPE",
                             underlying="day_of_week_effect")])
        self.assertEqual(a["max_concurrency"], 3)
        self.assertAlmostEqual(a["time_share_3plus"], 0.02)
        self.assertAlmostEqual(
            a["gross_notional_exposure"]["max_usd"], 30_000.0)
        # time-weighted mean: (10+10+2) trade-hours x $10k / 100h
        self.assertAlmostEqual(
            a["gross_notional_exposure"]["time_weighted_mean_usd"], 2_200.0)

    def test_half_open_no_overlap_at_exit(self):
        a = _analyze([_trade(0, 10), _trade(10, 20, coin="ETH")])
        self.assertEqual(a["max_concurrency"], 1)
        self.assertEqual(a["overlap_by_coin_pair"], {})

    def test_entry_context_already_open(self):
        rows = [_trade(0, 50, net=100), _trade(10, 60, net=-20, coin="ETH"),
                _trade(20, 30, net=5, coin="HYPE",
                       underlying="day_of_week_effect")]
        a = _analyze(rows)
        ctx = a["entry_context_already_open"]
        self.assertEqual(ctx["entered_flat"]["trades"], 1)
        self.assertEqual(ctx["entered_1_open"]["trades"], 1)
        self.assertEqual(ctx["entered_2_open"]["trades"], 1)
        self.assertAlmostEqual(ctx["entered_2_open"]["net_pnl_usd"], 5.0)

    def test_simultaneous_entries_not_already_open(self):
        rows = [_trade(0, 10, coin=c,
                       underlying="day_of_week_effect")
                for c in ("BTC", "ETH", "HYPE")]
        a = _analyze(rows)
        self.assertEqual(
            a["entry_context_already_open"]["entered_flat"]["trades"], 3)
        self.assertEqual(
            a["entry_context_inclusive_same_t"]["entered_2_open"]["trades"], 3)
        self.assertEqual(a["max_concurrency"], 3)

    def test_pair_overlap_hours(self):
        a = _analyze([_trade(0, 10), _trade(5, 15, coin="ETH")])
        pair = a["overlap_by_coin_pair"]["BTC|ETH"]
        self.assertEqual(pair["pairs"], 1)
        self.assertAlmostEqual(pair["overlap_hours"], 5.0)

    def test_gate_fails_when_never_flat(self):
        a = _analyze([_trade(0, 100)])
        self.assertFalse(a["gate"]["passes"])

    def test_empty_fails_closed(self):
        self.assertFalse(analyze(pd.DataFrame([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
