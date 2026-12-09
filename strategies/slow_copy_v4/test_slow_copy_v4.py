"""Unit tests for slow_copy_v4 (batch 60). No network: all fills,
candles, and rankings are synthetic or local temp files; the live
Hyperliquid endpoints are never called.

Run from the repo root::

    python3 -m unittest discover -s strategies/slow_copy_v4 -t .
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.slow_copy_v4 import fill_model as FM  # noqa: E402
from strategies.slow_copy_v4 import book as BOOK  # noqa: E402
from strategies.slow_copy_v4 import eligibility as EL  # noqa: E402
from strategies.slow_copy_v4 import gap_ledger as GL  # noqa: E402

H = 3_600_000  # one hour in ms


def _candles(rows):
    """1h candle DataFrame from [(t, o, h, l, c), ...]."""
    return pd.DataFrame(rows, columns=["t", "o", "h", "l", "c"])


def _bar(o, h, l, c, t=0):
    return {"t": t, "o": o, "h": h, "l": l, "c": c}


def _fill(coin="BTC", time_ms=0, px="100.0", sz="1.0",
          direction="Open Long", closed_pnl="0", fee="0.15"):
    return {"coin": coin, "time": time_ms, "px": px, "sz": sz,
            "dir": direction, "side": "B" if "Long" in direction else "A",
            "closedPnl": closed_pnl, "fee": fee}


def _round_trips(n=25, entry_px=100.0, exit_px=102.0, hold_h=5):
    """n identical long round trips: entry at t=0, exit hold_h later."""
    return [{"coin": "BTC", "side": 1, "entry_px": entry_px,
             "entry_ts_ms": 0, "exit_px": exit_px,
             "exit_ts_ms": hold_h * H, "hold_s": hold_h * 3600,
             "matched_sz": 1.0} for _ in range(n)]


def _ranking_row(w1_600=5.0, w2_600=5.0, w2_300=3.0, r1_60=2.0,
                 r2_60=2.0, r1_fills=20, r2_fills=20):
    return {"w1_600s_bp": w1_600, "w1_600s_n": 100, "w1_fills": 100,
            "w2_600s_bp": w2_600, "w2_600s_n": 100, "w2_fills": 100,
            "w2_300s_bp": w2_300, "w2_300s_n": 100,
            "r1_60s_bp": r1_60, "r1_60s_n": 20, "r1_fills": r1_fills,
            "r2_60s_bp": r2_60, "r2_60s_n": 20, "r2_fills": r2_fills,
            "addr_prefix": "0x00000000"}


class TestFillModel(unittest.TestCase):
    def test_touch_does_not_fill(self):
        # The stratmill rule: a bar whose low merely TOUCHES the
        # limit (low == L) does not fill — the queue ahead absorbs it.
        bars = [_bar(100.0, 101.0, 100.0, 100.5)]
        res = FM.attempt_leg(100.0, 1, bars)
        self.assertFalse(res["filled"])
        self.assertEqual(res["reason"], "no-trade-through")

    def test_trade_through_fills_buy(self):
        bars = [_bar(100.0, 101.0, 99.9, 100.5)]
        res = FM.attempt_leg(100.0, 1, bars)
        self.assertTrue(res["filled"])
        self.assertEqual(res["fill_px"], 100.0)
        self.assertEqual(res["bar_index"], 0)

    def test_sell_fills_only_on_high_through(self):
        self.assertFalse(FM.attempt_leg(100.0, -1,
                                        [_bar(100.0, 100.0, 99.0, 99.5)])["filled"])
        self.assertTrue(FM.attempt_leg(100.0, -1,
                                       [_bar(100.0, 100.1, 99.0, 99.5)])["filled"])

    def test_touch_does_not_fill_sell(self):
        bars = [_bar(100.0, 100.0, 99.0, 99.5)]
        res = FM.attempt_leg(100.0, -1, bars)
        self.assertFalse(res["filled"])
        self.assertEqual(res["reason"], "no-trade-through")

    def test_slippage_cap_checked_per_bar(self):
        # First bar's open is > 0.1% worse (cap trips); second bar's
        # open is fine and trades through -> fills on bar 1.
        bars = [_bar(100.2, 101.0, 99.0, 100.5, t=0),
                _bar(100.0, 101.0, 99.0, 100.5, t=H)]
        res = FM.attempt_leg(100.0, 1, bars)
        self.assertTrue(res["filled"])
        self.assertEqual(res["bar_index"], 1)

    def test_all_bars_cap_tripped(self):
        bars = [_bar(100.2, 101.0, 99.0, 100.5),
                _bar(100.3, 101.0, 99.0, 100.5)]
        res = FM.attempt_leg(100.0, 1, bars)
        self.assertFalse(res["filled"])
        self.assertEqual(res["reason"], "slippage-cap")

    def test_no_bar(self):
        res = FM.attempt_leg(100.0, 1, [])
        self.assertFalse(res["filled"])
        self.assertEqual(res["reason"], "no-bar")

    def test_patience_window_uses_later_bars(self):
        # Bar 0 touches only, bar 1 is flat, bar 2 trades through.
        bars = [_bar(100.0, 101.0, 100.0, 100.5, t=0),
                _bar(100.0, 100.5, 100.0, 100.2, t=H),
                _bar(100.0, 101.0, 98.0, 99.0, t=2 * H)]
        res = FM.attempt_leg(100.0, 1, bars)
        self.assertTrue(res["filled"])
        self.assertEqual(res["bar_index"], 2)

    def test_touch_model_fills_where_trade_through_does_not(self):
        # Diagnostic comparison: the old touch rule fills on a
        # touch; the new model does not. Same bars, different answer.
        bars = [_bar(100.0, 101.0, 100.0, 100.5)]
        self.assertTrue(FM.attempt_leg_touch(100.0, 1, bars)["filled"])
        self.assertFalse(FM.attempt_leg(100.0, 1, bars)["filled"])

    def test_estimate_fill_rate(self):
        # Entry at t=0 (px 100): bar0 low 99 trades through -> fills.
        # Exit at t=5h (px 102): bars at 6h/7h/8h, first has high
        # 103 > 102 -> fills. Both legs fill under both models.
        rows = [(i * H, 100.0, 101.0, 99.0, 100.0) for i in range(10)]
        rows[6] = (6 * H, 102.0, 103.0, 101.0, 102.5)
        candles = {"BTC": _candles(rows)}
        est = FM.estimate_fill_rate(_round_trips(10), candles)
        self.assertEqual(est["n_trips"], 10)
        self.assertAlmostEqual(est["both_fill_rate"], 1.0)
        self.assertAlmostEqual(est["touch_both_fill_rate"], 1.0)

    def test_estimate_fill_rate_zero_trips(self):
        est = FM.estimate_fill_rate([], {"BTC": _candles([])})
        self.assertEqual(est["n_trips"], 0)
        self.assertIsNone(est["both_fill_rate"])


class TestBook(unittest.TestCase):
    def _candles(self):
        # Bar 0: low 99 -> buy at 100 fills. Bar 6: high 103 -> the
        # exit leg (sell at 102) fills. Window end: bar 9 close 101.
        rows = [(i * H, 100.0, 101.0, 99.0, 100.0) for i in range(10)]
        rows[6] = (6 * H, 102.0, 103.0, 101.0, 102.5)
        rows[9] = (9 * H, 101.0, 101.5, 100.5, 101.0)
        return {"BTC": _candles(rows), "ETH": _candles(rows),
                "HYPE": _candles(rows)}

    def test_filled_trade_net_is_edge_minus_two_fees(self):
        candles = self._candles()
        trades = BOOK.simulate(_round_trips(1), candles, 10 * H)
        t = trades[0]
        self.assertEqual(t["status"], "filled")
        self.assertEqual(t["wallet"], "")  # no wallet label on input
        # Leader edge: long 100 -> 102 on $1,000 = +$20; fees $0.30.
        self.assertAlmostEqual(t["leader_edge_usd"], 20.0)
        self.assertAlmostEqual(t["follower_net_usd"], 19.70)
        self.assertAlmostEqual(t["gap_usd"], 0.30)
        self.assertAlmostEqual(t["fees_usd"], 0.30)

    def test_wallet_label_carried(self):
        candles = self._candles()
        trips = _round_trips(1)
        trips[0]["wallet"] = "TestWallet"
        trades = BOOK.simulate(trips, candles, 10 * H)
        self.assertEqual(trades[0]["wallet"], "TestWallet")

    def test_entry_missed_costs_nothing(self):
        # Entry at 90: no bar trades below 90 -> entry missed.
        candles = self._candles()
        trips = _round_trips(1, entry_px=90.0, exit_px=92.0)
        trades = BOOK.simulate(trips, candles, 10 * H)
        t = trades[0]
        self.assertEqual(t["status"], "entry-missed")
        self.assertEqual(t["follower_net_usd"], 0.0)
        self.assertEqual(t["fees_usd"], 0.0)

    def test_exit_missed_marks_and_reserves_exit_fee(self):
        # Exit at 110: no bar's high exceeds 110 -> exit missed.
        candles = self._candles()
        trips = _round_trips(1, entry_px=100.0, exit_px=110.0)
        trades = BOOK.simulate(trips, candles, 10 * H)
        t = trades[0]
        self.assertEqual(t["status"], "exit-missed")
        self.assertAlmostEqual(t["follower_exit_px"], 101.0)  # window-end close
        self.assertAlmostEqual(t["exit_fee_reserve_usd"], 0.15)
        self.assertAlmostEqual(t["fees_usd"], 0.15)  # entry leg only


class TestEligibility(unittest.TestCase):
    def _fills(self, n_pairs=25, hold_h=5):
        # Pairs start at t=H (fifo_pair drops ts_ms<=0 as missing)
        # and spread across BTC/ETH/HYPE so no coin exceeds 80%.
        coins = ("BTC", "ETH", "HYPE")
        fills = []
        for i in range(n_pairs):
            t0 = H + i * 24 * H
            coin = coins[i % 3]
            fills.append(_fill(coin=coin, time_ms=t0, px="100.0",
                              direction="Open Long"))
            # Exit at the same price (the uniform synthetic candles
            # open at 100, so a 102 exit would trip the 0.1%
            # slippage cap — a fixture artefact, not a model fact).
            fills.append(_fill(coin=coin, time_ms=t0 + hold_h * H,
                              px="100.0", direction="Close Long",
                              closed_pnl="0", fee="0.15"))
        return fills

    def _candles(self):
        # 700 hourly bars (~29 days): covers every synthetic entry
        # and exit. Low 99 trades through a 100 entry; high 103
        # trades through a 102 exit.
        rows = [(i * H, 100.0, 103.0, 99.0, 101.0) for i in range(700)]
        return {"BTC": _candles(rows), "ETH": _candles(rows),
                "HYPE": _candles(rows)}

    def test_eligible_wallet_passes_all_gates(self):
        ranking = {"TestWallet": _ranking_row()}
        res = EL.screen_wallet_v4("TestWallet", "0x00000000" + "0" * 32,
                                  self._fills(), self._candles(), ranking)
        self.assertTrue(res["eligible"], res["reasons"])
        self.assertAlmostEqual(res["median_hold_h"], 5.0)
        self.assertEqual(res["n_round_trips"], 25)
        self.assertEqual(res["n_in_scope_trips"], 25)

    def test_fill_rate_gate_fails_before_markout(self):
        # Hold is fine, but the entry price can never fill: bars
        # never trade below 100, so the expected fill rate is 0.
        # The fill-rate reason must come BEFORE any markout reason
        # in the reasons list (fills-first order).
        ranking = {"TestWallet": _ranking_row(w2_600=-5.0)}  # also bad
        fills = self._fills()
        rows = [(i * H, 100.0, 101.0, 100.0, 100.5) for i in range(700)]
        candles = {"BTC": _candles(rows), "ETH": _candles(rows),
                   "HYPE": _candles(rows)}
        res = EL.screen_wallet_v4("TestWallet", "0x00000000" + "0" * 32,
                                  fills, candles, ranking)
        self.assertFalse(res["eligible"])
        reasons = res["reasons"]
        fill_idx = next(i for i, r in enumerate(reasons)
                        if "fill rate" in r)
        markout_idx = next(i for i, r in enumerate(reasons)
                           if "markout_v2" in r)
        self.assertLess(fill_idx, markout_idx)

    def test_fast_wallet_fails_hold_gate(self):
        ranking = {"TestWallet": _ranking_row()}
        res = EL.screen_wallet_v4("TestWallet", "0x00000000" + "0" * 32,
                                  self._fills(hold_h=1), self._candles(),
                                  ranking)
        self.assertFalse(res["eligible"])
        self.assertTrue(any("median hold" in r for r in res["reasons"]))

    def test_missing_ranking_fails_explicitly(self):
        res = EL.screen_wallet_v4("TestWallet", "0x00000000" + "0" * 32,
                                  self._fills(), self._candles(), {})
        self.assertFalse(res["eligible"])
        self.assertTrue(any("no markout_v2 ranking" in r
                            for r in res["reasons"]))

    def test_60s_replication_not_measurable_is_flag_not_fail(self):
        ranking = {"TestWallet": _ranking_row(r1_fills=2, r2_fills=3,
                                             r2_60=None)}
        res = EL.screen_wallet_v4("TestWallet", "0x00000000" + "0" * 32,
                                  self._fills(), self._candles(), ranking)
        self.assertTrue(res["eligible"], res["reasons"])
        self.assertTrue(any("60s replication not measurable" in f
                            for f in res["flags"]))

    def test_60s_replication_negative_fails_when_measurable(self):
        ranking = {"TestWallet": _ranking_row(r2_60=-1.0)}
        res = EL.screen_wallet_v4("TestWallet", "0x00000000" + "0" * 32,
                                  self._fills(), self._candles(), ranking)
        self.assertFalse(res["eligible"])
        self.assertTrue(any("60s replication" in r for r in res["reasons"]))

    def test_ranking_loader_and_prefix_lookup(self):
        data = {"scores_w1": {"LB#3 0xabcdef12": {"fills": 50,
                "markout_600s_bp": 4.0, "markout_600s_n": 50}},
                "scores_w2": {"LB#3 0xabcdef12": {"fills": 60,
                "markout_600s_bp": 5.0, "markout_600s_n": 60,
                "markout_300s_bp": 3.0, "markout_300s_n": 60}},
                "scores_r1": {"LB#3 0xabcdef12": {"fills": 20,
                "markout_60s_bp": 1.0, "markout_60s_n": 20}},
                "scores_r2": {"LB#3 0xabcdef12": {"fills": 20,
                "markout_60s_bp": 2.0, "markout_60s_n": 20}}}
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                        delete=False) as fh:
            json.dump(data, fh)
            path = fh.name
        ranking = EL.load_markout_v2_ranking(path)
        # Re-ranked label finds the row by address prefix.
        row = EL.lookup_ranking(ranking, "LB#7 0xabcdef12",
                                "0xabcdef12" + "0" * 32)
        self.assertIsNotNone(row)
        self.assertEqual(row["w2_600s_bp"], 5.0)
        self.assertIsNone(EL.lookup_ranking(ranking, "Nobody",
                                            "0x99999999" + "0" * 32))
        self.assertEqual(EL.load_markout_v2_ranking("/no/such/file"), {})


class TestGapLedger(unittest.TestCase):
    def _trades(self):
        # 2 filled (+$19.70 each net), 1 exit-missed (entry fee
        # -$0.15 realized, MTM +$10 gross), 1 entry-missed ($0).
        return [
            {"wallet": "A", "status": "filled", "entry_ts_ms": 0,
             "leader_edge_usd": 20.0, "follower_net_usd": 19.70,
             "gap_usd": 0.30, "fees_usd": 0.30,
             "exit_fee_reserve_usd": 0.0},
            {"wallet": "A", "status": "filled", "entry_ts_ms": H,
             "leader_edge_usd": 20.0, "follower_net_usd": 19.70,
             "gap_usd": 0.30, "fees_usd": 0.30,
             "exit_fee_reserve_usd": 0.0},
            {"wallet": "B", "status": "exit-missed", "entry_ts_ms": 2 * H,
             "leader_edge_usd": 15.0, "follower_net_usd": 9.85,
             "gap_usd": 5.15, "fees_usd": 0.15,
             "exit_fee_reserve_usd": 0.15},
            {"wallet": "B", "status": "entry-missed", "entry_ts_ms": 3 * H,
             "leader_edge_usd": 8.0, "follower_net_usd": 0.0,
             "gap_usd": 8.0, "fees_usd": 0.0,
             "exit_fee_reserve_usd": 0.0},
        ]

    def test_exit_fee_reconciliation_identity(self):
        out = GL.summarize(self._trades())
        # Filled frame: 19.70 + 19.70 = 39.40. Open-lot entry fees:
        # -0.15 x 1 = -0.15. Realized must equal 39.25 exactly.
        self.assertAlmostEqual(out["filled_frame_net_usd"], 39.40)
        self.assertAlmostEqual(out["open_lot_entry_fees_usd"], -0.15)
        self.assertAlmostEqual(out["realized_net_usd"], 39.25)
        self.assertTrue(out["reconciliation"]["identity_holds"])
        # Exit-fee reserve: $0.15 still to pay on the 1 open lot.
        self.assertAlmostEqual(out["exit_fee_reserve_usd"], 0.15)
        # Unrealized MTM: 9.85 + 0.15 = 10.00 gross move.
        self.assertAlmostEqual(out["unrealized_mtm_usd"], 10.00)

    def test_v3_reconciliation_arithmetic(self):
        # v3's own numbers: realized -461.95, filled-frame -380.80,
        # 541 open lots x $0.15 = $81.15. The identity reproduces it.
        filled_frame = -380.80
        open_entry_fees = -541 * 0.15
        self.assertAlmostEqual(filled_frame + open_entry_fees, -461.95)

    def test_summarize_by_wallet_attributes_gaps(self):
        by_wallet = GL.summarize_by_wallet(self._trades())
        self.assertEqual(set(by_wallet), {"A", "B"})
        self.assertEqual(by_wallet["A"]["n"], 2)
        self.assertAlmostEqual(by_wallet["A"]["realized_net_usd"], 39.40)
        self.assertEqual(by_wallet["B"]["n"], 2)
        self.assertAlmostEqual(by_wallet["B"]["realized_net_usd"], -0.15)
        self.assertEqual(by_wallet["B"]["n_open_lots"], 1)

    def test_gate_requires_per_window_gap_share(self):
        # Pooled share 10% passes, but W1's share is 30% -> FAIL.
        summary = {"n": 150, "median_gap_share": 0.10,
                   "realized_net_usd": 100.0, "unrealized_mtm_usd": 0.0,
                   "exit_fee_reserve_usd": 0.0}
        windows = {"W1": {"n": 75, "median_gap_share": 0.30},
                   "W2": {"n": 75, "median_gap_share": 0.05}}
        verdict = GL.gate_verdict(summary, windows)
        self.assertEqual(verdict["verdict"], "FAIL")
        self.assertTrue(any("W1" in r for r in verdict["reasons"]))

    def test_gate_passes_when_all_windows_pass(self):
        summary = {"n": 150, "median_gap_share": 0.10,
                   "realized_net_usd": 100.0, "unrealized_mtm_usd": 0.0,
                   "exit_fee_reserve_usd": 0.0}
        windows = {"W1": {"n": 75, "median_gap_share": 0.10},
                   "W2": {"n": 75, "median_gap_share": 0.12}}
        verdict = GL.gate_verdict(summary, windows)
        self.assertEqual(verdict["verdict"], "PASS")

    def test_gate_inconclusive_below_100_trades(self):
        summary = {"n": 50, "median_gap_share": 0.10,
                   "realized_net_usd": 100.0}
        verdict = GL.gate_verdict(summary, {})
        self.assertEqual(verdict["verdict"], "INCONCLUSIVE")

    def test_gate_fails_on_negative_realized(self):
        summary = {"n": 150, "median_gap_share": 0.10,
                   "realized_net_usd": -5.0, "unrealized_mtm_usd": 500.0,
                   "exit_fee_reserve_usd": 1.50}
        verdict = GL.gate_verdict(summary, {})
        self.assertEqual(verdict["verdict"], "FAIL")
        # Unrealized MTM must not rescue the verdict.
        self.assertTrue(any("realized" in r for r in verdict["reasons"]))


class TestWindowConstants(unittest.TestCase):
    def test_windows_are_adjacent_30_day_halves(self):
        from strategies.slow_copy_v4 import run_backtest as RB
        self.assertEqual(RB.W_MID_MS - RB.W_START_MS, 15 * 24 * 3600 * 1000)
        self.assertEqual(RB.W_END_MS - RB.W_MID_MS, 15 * 24 * 3600 * 1000)
        self.assertEqual(RB.W_END_MS, 1796824800000)  # Dec 9 14:00 UTC


if __name__ == "__main__":
    unittest.main()
