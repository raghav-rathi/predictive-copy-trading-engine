"""Unit tests for forward_paper_v2 — synthetic data only.

No network, no live fills, no reads of the real candle cache or
the real v1 state file (the seed test writes its own fake v1
state to a temp file). Must pass with HOME pointed at an empty
directory.
"""

import json
import math
import os
import tempfile
import unittest
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from strategies.forward_paper_v2 import maker_fill_v2 as MF
from strategies.forward_paper_v2 import runner_v2 as R


def _ms(iso: str) -> int:
    return int(datetime.fromisoformat(iso).replace(
        tzinfo=timezone.utc).timestamp() * 1000)


def _frame(n: int, start_ms: int, price: float = 100.0) -> pd.DataFrame:
    """Flat synthetic 1h frame with all signal columns False."""
    t = [start_ms + i * 3_600_000 for i in range(n)]
    df = pd.DataFrame({
        "t": t,
        "o": [price] * n,
        "h": [price + 1.0] * n,
        "l": [price - 1.0] * n,
        "c": [price] * n,
        "v": [10.0] * n,
    })
    for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
        df[col] = False
    return df


def _position(entry_idx: int = 10, entry: float = 100.0,
              stop: float = 98.0, qty: float = 10.0) -> dict:
    return {
        "side": "long", "qty": qty, "entry": entry, "stop": stop,
        "target": None, "atr_v": 1.0, "peak": 101.0,
        "entry_idx": entry_idx, "entry_t": 0, "entry_post_idx": entry_idx - 1,
        "exit_requested": False, "exit_reason": None,
        "exit_first_request_idx": None, "exit_first_request_t": None,
        "exit_reposts": 0,
    }


class TestStrictFill(unittest.TestCase):
    def test_touch_does_not_fill_long(self):
        # v1 filled here (low <= limit); v2 must NOT.
        self.assertFalse(MF.trades_through_strict("long", 100.0, 101.0, 100.0))

    def test_trade_through_fills_long(self):
        self.assertTrue(MF.trades_through_strict("long", 100.0, 101.0, 99.99))

    def test_touch_does_not_fill_short(self):
        self.assertFalse(MF.trades_through_strict("short", 100.0, 100.0, 99.0))

    def test_trade_through_fills_short(self):
        self.assertTrue(MF.trades_through_strict("short", 100.0, 100.01, 99.0))

    def test_invalid_side_and_price(self):
        with self.assertRaises(ValueError):
            MF.trades_through_strict("flat", 100.0, 101.0, 99.0)
        with self.assertRaises(ValueError):
            MF.trades_through_strict("long", float("nan"), 101.0, 99.0)
        with self.assertRaises(ValueError):
            MF.trades_through_strict("long", 0.0, 101.0, 99.0)

    def test_first_fill_bar_strict_touch_only_is_none(self):
        highs = np.array([101.0, 101.0, 101.0])
        lows = np.array([100.0, 100.0, 100.0])  # touches only
        self.assertIsNone(
            MF.first_fill_bar_strict("long", 100.0, highs, lows, 0))

    def test_first_fill_bar_strict_finds_trade_through(self):
        highs = np.array([101.0, 101.0, 101.0])
        lows = np.array([100.0, 100.0, 99.5])
        self.assertEqual(
            MF.first_fill_bar_strict("long", 100.0, highs, lows, 0), 2)

    def test_first_fill_bar_strict_nan_never_fills(self):
        highs = np.array([100.0, np.nan])
        lows = np.array([np.nan, 99.0])
        self.assertEqual(
            MF.first_fill_bar_strict("long", 100.0, highs, lows, 0), 1)
        # Short: bar 0 only touches (high == limit), bar 1 is NaN.
        self.assertIsNone(
            MF.first_fill_bar_strict("short", 100.0, highs, lows, 0))

    def test_first_fill_bar_strict_window(self):
        highs = np.array([101.0] * 10)
        lows = np.array([100.0] * 9 + [99.0])
        # Trade-through is at index 9, outside a 6-bar window from 0.
        self.assertIsNone(
            MF.first_fill_bar_strict("long", 100.0, highs, lows, 0, window=6))
        self.assertEqual(
            MF.first_fill_bar_strict("long", 100.0, highs, lows, 4, window=6), 9)


class TestFeeMath(unittest.TestCase):
    def test_round_trip_fees_9bp(self):
        # 9bp round trip under the haircut model: 0.00045/side on
        # entry + exit notionals.
        fees = MF.round_trip_fees_usd(100.0, 110.0, 10.0, 0.00015, 0.00030)
        self.assertAlmostEqual(fees, 0.00045 * (1000.0 + 1100.0), places=6)

    def test_gross_pnl(self):
        self.assertAlmostEqual(MF.gross_pnl_usd("long", 100.0, 110.0, 10.0), 100.0)
        self.assertAlmostEqual(MF.gross_pnl_usd("short", 100.0, 90.0, 10.0), 100.0)
        self.assertAlmostEqual(MF.gross_pnl_usd("long", 100.0, 90.0, 10.0), -100.0)


class TestStrictReplay(unittest.TestCase):
    def test_stop_exit_waits_for_trade_through(self):
        # Position long @100, stop 98. Bar 12 low 97.5 triggers the
        # stop; exit limit posted at close[12] = 98.5. Bar 13 low
        # == 98.5 (touch only) must NOT fill under v2; bar 14 low
        # 98.0 < 98.5 fills.
        df = _frame(30, _ms("2026-12-08T00:00:00+00:00"))
        df.loc[12, "l"] = 97.5
        df.loc[12, "c"] = 98.5
        # Bar 13 touches the 98.5 exit limit exactly (high == limit):
        # a sell limit must NOT fill on a touch under v2.
        df.loc[13, "l"] = 98.5
        df.loc[13, "h"] = 98.5
        df.loc[13, "c"] = 98.5
        df.loc[14, "h"] = 99.0
        df.loc[14, "l"] = 98.0
        pos = _position(entry_idx=10)
        pos["entry_t"] = int(df.loc[10, "t"])
        book = {"equity": 10_000.0, "position": pos, "pending_entry": None,
                "pending_exit": None, "stats": R._zero_stats()}
        from strategies.day_of_week_effect.risk import RISK
        from strategies.execution_ab.cost_models import with_costs
        risk = with_costs(RISK, MF.COST_MODEL)
        res = R.replay_coin_alo_strict(df, risk, "BTC", "day_of_week_effect",
                                       start_idx=11, warmup=0, book=book,
                                       as_of="2026-12-09")
        self.assertEqual(len(res["fills"]), 1)
        fill = res["fills"][0]
        self.assertEqual(fill["exit_price"], 98.5)
        self.assertEqual(fill["exit_reason"], "stop")
        self.assertEqual(fill["execution"], "maker_alo_strict")
        self.assertEqual(fill["fill_model"], "strict_trade_through")
        # Exit posted at bar 12, filled at bar 14.
        self.assertEqual(fill["exit_wait_bars"], 2)
        self.assertIsNone(res["position"])

    def test_entry_touch_only_is_cancelled(self):
        # Long entry signal on bar 20 posts a limit at close 100.
        # (Bar 20, not 5: ATR(14) is NaN for the first 13 bars, so
        # an earlier signal cannot size a position.) Bars 21-26
        # only ever touch 100 (low == 100) — no fill, order
        # cancelled after the 6-bar window, no position.
        df = _frame(30, _ms("2026-12-08T00:00:00+00:00"))
        df.loc[20, "long_entry"] = True
        # Bars 21-26 touch the 100.0 limit exactly (low == limit):
        # no fill under v2, order cancelled after the 6-bar window.
        df.loc[21:26, "l"] = 100.0
        df.loc[21:26, "h"] = 101.0
        from strategies.day_of_week_effect.risk import RISK
        from strategies.execution_ab.cost_models import with_costs
        risk = with_costs(RISK, MF.COST_MODEL)
        res = R.replay_coin_alo_strict(df, risk, "BTC", "day_of_week_effect",
                                       start_idx=0, warmup=0,
                                       as_of="2026-12-09")
        self.assertEqual(res["stats"]["entries_posted"], 1)
        self.assertEqual(res["stats"]["entries_filled"], 0)
        self.assertEqual(res["stats"]["entries_cancelled"], 1)
        self.assertIsNone(res["position"])
        self.assertEqual(len(res["fills"]), 0)

    def test_entry_trade_through_fills(self):
        df = _frame(30, _ms("2026-12-08T00:00:00+00:00"))
        df.loc[20, "long_entry"] = True
        df.loc[21, "l"] = 100.0  # touch only — no fill
        df.loc[22, "l"] = 99.0  # trades through the 100.0 limit
        from strategies.day_of_week_effect.risk import RISK
        from strategies.execution_ab.cost_models import with_costs
        risk = with_costs(RISK, MF.COST_MODEL)
        res = R.replay_coin_alo_strict(df, risk, "BTC", "day_of_week_effect",
                                       start_idx=0, warmup=0,
                                       as_of="2026-12-09")
        self.assertEqual(res["stats"]["entries_filled"], 1)
        self.assertIsNotNone(res["position"])
        self.assertEqual(res["position"]["entry"], 100.0)
        self.assertEqual(res["position"]["entry_idx"], 22)


class TestStateSeedAndIdempotency(unittest.TestCase):
    def test_seed_copies_v1_books_verbatim(self):
        v1 = {
            "schema_version": 1,
            "oos_start_ms": 1796652000000,
            "books": {
                "hammer|HYPE": {
                    "equity": 9950.0,
                    "last_processed_t": 1796734800000,
                    "position": _position(),
                    "pending_entry": None,
                    "pending_exit": None,
                    "stats": {"entries_posted": 1, "entries_filled": 1,
                              "entries_cancelled": 0, "exits_posted": 0,
                              "exits_filled": 0, "exits_cancelled": 0},
                    "fills": [],
                },
            },
        }
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "v1.json")
            with open(path, "w") as fh:
                json.dump(v1, fh)
            state = R.seed_state(path)
        self.assertEqual(state["book"], "forward_paper_v2")
        self.assertEqual(state["fill_model"], "strict_trade_through")
        self.assertEqual(state["seed_last_processed_t"], 1796734800000)
        book = state["books"]["hammer|HYPE"]
        self.assertEqual(book["equity"], 9950.0)
        self.assertEqual(book["position"]["entry"], 100.0)
        self.assertEqual(book["last_processed_t"], 1796734800000)
        # Books absent from v1 start flat.
        self.assertIsNone(state["books"]["hammer|BTC"]["position"])
        self.assertEqual(state["books"]["hammer|BTC"]["equity"], 10_000.0)

    def test_load_state_rejects_wrong_fill_model(self):
        state = R.new_state()
        state["fill_model"] = "touch"
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "s.json")
            R.save_state(path, state)
            with self.assertRaises(ValueError):
                R.load_state(path)

    def test_run_oos_step_idempotent_on_synthetic_cache(self):
        # Synthetic candle cache in a temp dir; run twice, second
        # run must change nothing.
        with tempfile.TemporaryDirectory() as td:
            for coin in ("BTC", "ETH", "HYPE"):
                df = _frame(120, _ms("2026-12-07T14:00:00+00:00"))
                df.to_csv(os.path.join(td, f"{coin}_1h.csv"), index=False)
            state = R.new_state()
            s1 = R.run_oos_step(state, data_dir=td, as_of="2026-12-09")
            self.assertTrue(s1["changed"])
            self.assertEqual(s1["bars_processed"], 6 * 120)
            s2 = R.run_oos_step(state, data_dir=td, as_of="2026-12-09")
            self.assertFalse(s2["changed"])
            self.assertEqual(s2["bars_processed"], 0)
            self.assertEqual(s2["fills_added"], 0)


if __name__ == "__main__":
    unittest.main()
