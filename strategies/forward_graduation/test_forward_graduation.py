"""Unit tests for strategies/forward_graduation.

Self-contained synthetic data only: every frame is built in-memory
(or written to a tmp dir by the test itself), no network, no repo
data files, no HOME reads — the suite passes with HOME pointed at
an empty dir:

    python3 -m unittest discover -s strategies/forward_graduation -t . -v
"""

from __future__ import annotations

import os
import tempfile
import unittest

import numpy as np
import pandas as pd

from strategies.base import RiskConfig
from strategies.execution_ab.cost_models import MAKER_HAIRCUT, with_costs
from strategies.forward_graduation import maker_fill as mf
from strategies.forward_graduation import runner as R
from strategies.hammer import indicators as ham_ind
from strategies.hammer import risk as ham_risk
from strategies.hammer import signals as ham_sig

HOUR_MS = 3_600_000
BASE_T = 1796652000000  # 2026-12-07 14:00 UTC (first OOS bar)


def _risk(**overrides) -> RiskConfig:
    """Hammer risk under the graduation (maker-haircut) cost model."""
    base = with_costs(ham_risk.RISK, MAKER_HAIRCUT)
    for k, v in overrides.items():
        setattr(base, k, v)
    return base


def _frame_from_bars(bars, start_t: int = BASE_T) -> pd.DataFrame:
    """bars: list of (o, h, l, c). Adds t/v and empty signal columns."""
    n = len(bars)
    o = np.array([b[0] for b in bars], dtype=float)
    h = np.array([b[1] for b in bars], dtype=float)
    l = np.array([b[2] for b in bars], dtype=float)
    c = np.array([b[3] for b in bars], dtype=float)
    return pd.DataFrame({
        "t": np.array([start_t + i * HOUR_MS for i in range(n)], dtype=np.int64),
        "o": o, "h": h, "l": l, "c": c,
        "v": np.full(n, 100.0),
        "long_entry": np.zeros(n, dtype=bool),
        "short_entry": np.zeros(n, dtype=bool),
        "long_exit": np.zeros(n, dtype=bool),
        "short_exit": np.zeros(n, dtype=bool),
    })


def _flat_bars(n: int, px: float = 100.0):
    """n flat bars: o=c=px, h=px+0.5, l=px-0.5 (TR 1.0, no shapes)."""
    return [(px, px + 0.5, px - 0.5, px) for _ in range(n)]


def _hammer_frame(n_bars: int = 150) -> pd.DataFrame:
    """Synthetic 150-bar frame with one deterministic hammer trade.

    Bars 0..59 decline 200 -> 141 (EMA(50) warms, no shapes).
    Bar 60 is a hammer (o=140, h=140.5, l=130, c=140.2).
    Bar 61 confirms (close 141.5 > high[60]) -> long_entry;
    the ALO order posts at close 141.5 and fills on bar 62
    (low 141.0). Price then falls 2/bar; the 2xATR stop is
    breached and the exit posts as a limit at that bar's close
    and fills on the next bar (its high reaches the limit).
    Bars 75+ bounce then go flat; no further signals.
    """
    bars = []
    for i in range(60):
        c = 200.0 - i
        o = c + 1.0 if i == 0 else 200.0 - (i - 1)
        bars.append((o, c + 0.5, c - 0.5, c))
    bars.append((140.0, 140.5, 130.0, 140.2))          # 60: hammer
    bars.append((140.2, 142.0, 140.0, 141.5))          # 61: confirmation
    bars.append((141.5, 143.0, 141.0, 142.0))          # 62: fill bar
    bars.append((142.0, 142.5, 141.0, 141.5))          # 63
    c = 140.0
    for _ in range(64, 75):                            # 64..74: -2/bar
        bars.append((c + 2.0, c + 0.5, c - 0.5, c))
        c -= 2.0
    bars.append((120.0, 122.0, 119.5, 121.5))          # 75: bounce
    for _ in range(76, n_bars):                        # 76+: flat
        bars.append((121.5, 122.0, 121.0, 121.5))
    df = _frame_from_bars(bars)
    return ham_sig.add_signals(ham_ind.add_indicators(df))


class TestMakerFill(unittest.TestCase):
    def test_trades_through_long_touch_counts(self):
        self.assertTrue(mf.trades_through("long", 100.0, 101.0, 100.0))
        self.assertTrue(mf.trades_through("long", 100.0, 101.0, 99.9))
        self.assertFalse(mf.trades_through("long", 100.0, 101.0, 100.1))

    def test_trades_through_short_touch_counts(self):
        self.assertTrue(mf.trades_through("short", 100.0, 100.0, 99.0))
        self.assertTrue(mf.trades_through("short", 100.0, 100.1, 99.0))
        self.assertFalse(mf.trades_through("short", 100.0, 99.9, 99.0))

    def test_trades_through_rejects_bad_inputs(self):
        with self.assertRaises(ValueError):
            mf.trades_through("sideways", 100.0, 101.0, 99.0)
        with self.assertRaises(ValueError):
            mf.trades_through("long", float("nan"), 101.0, 99.0)
        with self.assertRaises(ValueError):
            mf.trades_through("long", 0.0, 101.0, 99.0)

    def test_first_fill_bar_finds_first_trade_through(self):
        highs = np.array([101.0, 101.0, 101.0, 101.0])
        lows = np.array([100.5, 100.2, 99.8, 99.0])
        self.assertEqual(mf.first_fill_bar("long", 100.0, highs, lows, 0), 2)
        self.assertEqual(mf.first_fill_bar("long", 100.0, highs, lows, 2), 2)
        self.assertEqual(mf.first_fill_bar("long", 100.0, highs, lows, 3), 3)

    def test_first_fill_bar_respects_window(self):
        highs = np.array([101.0] * 8)
        lows = np.array([100.5] * 6 + [99.0, 99.0])
        # Trade-through on bar 6 is inside a 6-bar window from 1.
        self.assertEqual(mf.first_fill_bar("long", 100.0, highs, lows, 1, window=6), 6)
        # ... but not inside a 5-bar window.
        self.assertIsNone(mf.first_fill_bar("long", 100.0, highs, lows, 1, window=5))
        # No trade-through at all -> None.
        self.assertIsNone(mf.first_fill_bar("long", 90.0, highs, lows, 0))

    def test_first_fill_bar_ignores_nan(self):
        highs = np.array([101.0, 101.0, 101.0])
        lows = np.array([np.nan, np.nan, 99.0])
        self.assertEqual(mf.first_fill_bar("long", 100.0, highs, lows, 0), 2)
        self.assertIsNone(mf.first_fill_bar("long", 100.0, highs,
                                            np.array([np.nan] * 3), 0))

    def test_first_fill_bar_empty_and_zero_window(self):
        self.assertIsNone(mf.first_fill_bar("long", 100.0,
                                            np.array([]), np.array([]), 0))
        self.assertIsNone(mf.first_fill_bar("long", 100.0,
                                            np.array([101.0]), np.array([99.0]),
                                            0, window=0))

    def test_round_trip_fees_are_9bp(self):
        self.assertAlmostEqual(mf.COST_MODEL.round_trip_bp, 9.0)
        fees = mf.round_trip_fees_usd(100.0, 98.0, 50.0,
                                      MAKER_HAIRCUT.fee_rate,
                                      MAKER_HAIRCUT.slippage_rate)
        # (0.015% + 0.03%) per side on entry + exit notionals.
        self.assertAlmostEqual(fees, 0.00045 * (100.0 * 50 + 98.0 * 50), places=9)

    def test_gross_pnl(self):
        self.assertAlmostEqual(mf.gross_pnl_usd("long", 100.0, 110.0, 2.0), 20.0)
        self.assertAlmostEqual(mf.gross_pnl_usd("short", 100.0, 90.0, 2.0), 20.0)
        self.assertAlmostEqual(mf.gross_pnl_usd("short", 100.0, 110.0, 2.0), -20.0)


class TestAloReplay(unittest.TestCase):
    def _replay(self, df, risk=None, warmup=0, start_idx=0, book=None):
        return R.replay_coin_alo(df, risk or _risk(), "BTC", "hammer",
                                 start_idx=start_idx, warmup=warmup,
                                 book=book)

    def test_entry_fills_at_limit_when_bar_trades_through(self):
        bars = _flat_bars(21) + [(100.0, 100.5, 100.2, 100.0),
                                 (100.0, 100.5, 100.1, 100.0),
                                 (100.0, 100.5, 99.9, 100.0),
                                 (100.0, 100.5, 99.5, 100.0)]
        df = _frame_from_bars(bars)
        df.loc[20, "long_entry"] = True
        res = self._replay(df)
        # Posted at close[20]=100, first trade-through is bar 23.
        self.assertEqual(res["stats"]["entries_posted"], 1)
        self.assertEqual(res["stats"]["entries_filled"], 1)
        self.assertEqual(res["stats"]["entries_cancelled"], 0)
        self.assertIsNotNone(res["position"])
        self.assertAlmostEqual(res["position"]["entry"], 100.0)
        self.assertEqual(res["position"]["entry_idx"], 23)
        self.assertEqual(res["position"]["entry_post_idx"], 20)

    def test_entry_fills_on_last_window_bar(self):
        bars = _flat_bars(21)
        for _ in range(5):  # bars 21..25: no trade-through
            bars.append((101.0, 101.5, 100.5, 101.0))
        bars.append((101.0, 101.5, 99.9, 101.0))  # bar 26: 6th window bar
        bars.append((101.0, 101.5, 100.5, 101.0))
        df = _frame_from_bars(bars)
        df.loc[20, "long_entry"] = True
        res = self._replay(df)
        self.assertEqual(res["stats"]["entries_filled"], 1)
        self.assertEqual(res["position"]["entry_idx"], 26)

    def test_entry_cancelled_when_price_runs_away(self):
        bars = _flat_bars(21)
        px = 101.0
        for _ in range(7):  # bars 21..27 rally away from the 100 limit
            bars.append((px, px + 0.5, px - 0.5, px))
            px += 1.0
        df = _frame_from_bars(bars)
        df.loc[20, "long_entry"] = True
        res = self._replay(df)
        self.assertEqual(res["stats"]["entries_posted"], 1)
        self.assertEqual(res["stats"]["entries_cancelled"], 1)
        self.assertEqual(res["stats"]["entries_filled"], 0)
        self.assertIsNone(res["position"])
        self.assertEqual(res["fills"], [])

    def test_short_entry_fills_at_limit(self):
        bars = _flat_bars(21) + [(100.0, 99.5, 99.0, 100.0),
                                 (100.0, 100.2, 99.0, 100.0),
                                 (100.0, 100.5, 99.0, 100.0)]
        df = _frame_from_bars(bars)
        df.loc[20, "short_entry"] = True
        res = self._replay(df)
        self.assertEqual(res["stats"]["entries_filled"], 1)
        self.assertEqual(res["position"]["side"], "short")
        self.assertAlmostEqual(res["position"]["entry"], 100.0)
        self.assertEqual(res["position"]["entry_idx"], 22)

    def test_stop_exit_fills_at_limit_below_stop(self):
        # ATR is 1.0 on the flat prefix: stop = 100 - 2*1.0 = 98.
        bars = _flat_bars(21)
        bars.append((100.0, 100.5, 99.9, 100.0))   # 21: entry fills at 100
        bars.append((100.0, 100.5, 99.0, 99.0))    # 22: falls, no breach
        bars.append((99.0, 99.5, 98.0, 98.0))      # 23: low == stop -> exit posts at 98
        bars.append((98.0, 98.5, 97.5, 98.0))      # 24: high 98.5 >= 98 -> fills at 98
        bars.append((98.0, 98.5, 97.5, 98.0))      # 25
        df = _frame_from_bars(bars)
        df.loc[20, "long_entry"] = True
        res = self._replay(df)
        self.assertEqual(len(res["fills"]), 1)
        fill = res["fills"][0]
        self.assertEqual(fill["side"], "long")
        self.assertAlmostEqual(fill["entry_price"], 100.0)
        self.assertAlmostEqual(fill["exit_price"], 98.0)  # limit, below the stop's intent
        self.assertEqual(fill["exit_reason"], "stop")
        self.assertAlmostEqual(fill["gross_pnl_usd"], -100.0)  # (98-100)*50
        self.assertAlmostEqual(fill["fees_usd"], 0.00045 * (5000.0 + 4900.0), places=6)
        self.assertAlmostEqual(fill["net_pnl_usd"], -100.0 - 4.455, places=6)
        self.assertEqual(fill["cost_model"], "maker_haircut")
        self.assertAlmostEqual(fill["round_trip_bp"], 9.0)
        self.assertEqual(fill["execution"], "maker_alo")
        self.assertEqual(res["stats"]["exits_filled"], 1)
        self.assertIsNone(res["position"])

    def test_cancelled_exit_reposts_and_fills(self):
        # Same setup as the stop test, but bars after the exit posts
        # gap down and never trade back up to the limit for 6 bars:
        # the exit cancels, re-posts at the new close, then fills.
        bars = _flat_bars(21)
        bars.append((100.0, 100.5, 99.9, 100.0))   # 21: entry fills at 100
        bars.append((100.0, 100.5, 99.0, 99.0))    # 22
        bars.append((99.0, 99.5, 98.0, 98.0))      # 23: stop breach, exit posts at 98
        for px in (96.0, 95.0, 94.0, 93.0, 92.0, 91.0):  # 24..29: gap-down, no fill
            bars.append((px, px + 0.5, px - 0.5, px))
        bars.append((90.0, 91.5, 89.5, 91.0))      # 30: high 91.5 >= reposted 91 -> fills at 91
        bars.append((90.0, 90.5, 89.5, 90.0))      # 31
        df = _frame_from_bars(bars)
        df.loc[20, "long_entry"] = True
        res = self._replay(df)
        self.assertEqual(len(res["fills"]), 1)
        fill = res["fills"][0]
        self.assertEqual(fill["exit_reason"], "stop")
        self.assertAlmostEqual(fill["exit_price"], 91.0)  # reposted limit, not the 98 post
        self.assertGreater(fill["exit_wait_bars"], 6)
        self.assertGreaterEqual(fill["exit_reposts"], 1)
        self.assertEqual(res["stats"]["exits_cancelled"], 1)
        self.assertEqual(res["stats"]["exits_posted"], 2)

    def test_max_hold_exit(self):
        bars = _flat_bars(30)
        bars[21] = (100.0, 100.5, 99.9, 100.0)  # entry fills on bar 21
        df = _frame_from_bars(bars)
        df.loc[20, "long_entry"] = True
        res = self._replay(df, risk=_risk(max_hold_bars=3))
        self.assertEqual(len(res["fills"]), 1)
        fill = res["fills"][0]
        self.assertEqual(fill["exit_reason"], "max_hold")
        self.assertEqual(fill["bars_held"], 4)  # filled bar 25, entered bar 21
        self.assertAlmostEqual(fill["exit_price"], 100.0)

    def test_signal_exit(self):
        bars = _flat_bars(30)
        bars[21] = (100.0, 100.5, 99.9, 100.0)  # entry fills on bar 21
        df = _frame_from_bars(bars)
        df.loc[20, "long_entry"] = True
        df.loc[24, "long_exit"] = True  # read at bar 25 -> exit posts at close[25]
        res = self._replay(df)
        self.assertEqual(len(res["fills"]), 1)
        self.assertEqual(res["fills"][0]["exit_reason"], "signal")
        self.assertAlmostEqual(res["fills"][0]["exit_price"], 100.0)

    def test_warmup_gate_blocks_early_entries(self):
        # Signal at bar 20 (ATR(14) warm by then): warmup=25 blocks
        # it, warmup=0 lets it post.
        bars = _flat_bars(30)
        df = _frame_from_bars(bars)
        df.loc[20, "long_entry"] = True
        res = self._replay(df, warmup=25)
        self.assertEqual(res["stats"]["entries_posted"], 0)
        self.assertIsNone(res["position"])
        res2 = self._replay(df, warmup=0)
        self.assertEqual(res2["stats"]["entries_posted"], 1)

    def test_cold_atr_skips_entry_without_crashing(self):
        # 10 bars only: ATR(14) is all NaN -> no entry can size.
        bars = _flat_bars(10)
        df = _frame_from_bars(bars)
        df.loc[5, "long_entry"] = True
        res = self._replay(df, warmup=0)
        self.assertEqual(res["stats"]["entries_posted"], 0)
        self.assertEqual(res["fills"], [])

    def test_hammer_frame_one_deterministic_trade(self):
        df = _hammer_frame()
        res = self._replay(df, warmup=ham_risk.WARMUP)
        self.assertEqual(len(res["fills"]), 1)
        fill = res["fills"][0]
        self.assertEqual(fill["side"], "long")
        self.assertAlmostEqual(fill["entry_price"], 141.5)
        self.assertEqual(fill["exit_reason"], "stop")
        self.assertLess(fill["exit_price"], fill["entry_price"])
        self.assertEqual(fill["entry_wait_bars"], 1)
        # The decline gaps down 2/bar, so the stop exit (posted at
        # the trigger bar's close) never trades through for 6 bars:
        # it cancels, re-posts lower, and only fills on the flat
        # bounce bars. The exit therefore waits >6 bars with
        # reposts, and fills far below the stop — the honest cost
        # of a maker-only exit in a fast move.
        self.assertGreater(fill["exit_wait_bars"], 6)
        self.assertGreaterEqual(fill["exit_reposts"], 1)
        self.assertEqual(res["stats"]["exits_cancelled"], 2)
        self.assertIsNone(res["position"])

    def test_no_lookahead_prefix(self):
        full = _hammer_frame()
        trunc = full.iloc[:100].copy()
        trunc = ham_sig.add_signals(ham_ind.add_indicators(
            trunc.drop(columns=["long_entry", "short_entry",
                                "long_exit", "short_exit",
                                "ema50", "atr14"])))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            np.testing.assert_array_equal(
                trunc[col].to_numpy(dtype=bool),
                full[col].iloc[:100].to_numpy(dtype=bool),
                err_msg=f"signal {col} differs on the shared prefix")
        # Replay equivalence: truncated replay == full replay's fills
        # whose exit falls inside the truncation.
        risk = _risk()
        res_full = self._replay(full, risk=risk, warmup=ham_risk.WARMUP)
        res_trunc = self._replay(trunc, risk=risk, warmup=ham_risk.WARMUP)
        last_t = int(trunc["t"].iloc[-1])
        expect = [f for f in res_full["fills"] if f["exit_t"] <= last_t]
        self.assertEqual(res_trunc["fills"], expect)


class TestOosState(unittest.TestCase):
    def _write_csv(self, data_dir: str, df: pd.DataFrame, coin: str = "BTC"):
        path = os.path.join(data_dir, f"{coin}_1h.csv")
        df[["t", "o", "h", "l", "c", "v"]].to_csv(path, index=False)

    def test_resume_matches_uninterrupted(self):
        # Fills carry the run date that closed them, so a resume
        # across days legitimately differs in `as_of` only; compare
        # with that field stripped.
        def _fills_no_asof(state, key):
            return [{k: v for k, v in f.items() if k != "as_of"}
                    for f in state["books"][key]["fills"]]

        full = _hammer_frame()
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = os.path.join(tmp, "candles")
            os.makedirs(data_dir)
            # Run A: full frame in one step.
            self._write_csv(data_dir, full)
            state_a = R.new_state(oos_start_ms=BASE_T)
            sum_a = R.run_oos_step(state_a, oos_start_ms=BASE_T, as_of="2026-12-08",
                                   coins=["BTC"], data_dir=data_dir)
            self.assertTrue(sum_a["changed"])
            # Run B: first 62 bars (entry posted at bar 61, unfilled), then the rest.
            self._write_csv(data_dir, full.iloc[:62])
            state_b = R.new_state(oos_start_ms=BASE_T)
            sum_b1 = R.run_oos_step(state_b, oos_start_ms=BASE_T, as_of="2026-12-08",
                                    coins=["BTC"], data_dir=data_dir)
            self.assertTrue(sum_b1["changed"])
            book_b = state_b["books"]["hammer|BTC"]
            self.assertIsNotNone(book_b["pending_entry"])
            self.assertIsNone(book_b["position"])
            # JSON round-trip, as a real daily run does (save/load).
            state_path = os.path.join(tmp, "paper_state.json")
            R.save_state(state_path, state_b)
            state_b = R.load_state(state_path)
            self._write_csv(data_dir, full)
            sum_b2 = R.run_oos_step(state_b, oos_start_ms=BASE_T, as_of="2026-12-09",
                                    coins=["BTC"], data_dir=data_dir)
            self.assertTrue(sum_b2["changed"])
            self.assertEqual(_fills_no_asof(state_b, "hammer|BTC"),
                             _fills_no_asof(state_a, "hammer|BTC"))
            self.assertAlmostEqual(state_b["books"]["hammer|BTC"]["equity"],
                                   state_a["books"]["hammer|BTC"]["equity"])
            # Run C: truncate at 64 (position open, no exit yet), resume.
            self._write_csv(data_dir, full.iloc[:64])
            state_c = R.new_state(oos_start_ms=BASE_T)
            R.run_oos_step(state_c, oos_start_ms=BASE_T, as_of="2026-12-08",
                           coins=["BTC"], data_dir=data_dir)
            book_c = state_c["books"]["hammer|BTC"]
            self.assertIsNotNone(book_c["position"])
            self.assertIsNone(book_c["pending_exit"])
            R.save_state(state_path, state_c)
            state_c = R.load_state(state_path)
            self._write_csv(data_dir, full)
            R.run_oos_step(state_c, oos_start_ms=BASE_T, as_of="2026-12-09",
                           coins=["BTC"], data_dir=data_dir)
            self.assertEqual(_fills_no_asof(state_c, "hammer|BTC"),
                             _fills_no_asof(state_a, "hammer|BTC"))
            self.assertAlmostEqual(state_c["books"]["hammer|BTC"]["equity"],
                                   state_a["books"]["hammer|BTC"]["equity"])

    def test_idempotent_rerun_writes_identical_bytes(self):
        full = _hammer_frame()
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = os.path.join(tmp, "candles")
            os.makedirs(data_dir)
            self._write_csv(data_dir, full)
            state_path = os.path.join(tmp, "paper_state.json")
            state = R.new_state(oos_start_ms=BASE_T)
            s1 = R.run_oos_step(state, oos_start_ms=BASE_T, as_of="2026-12-08",
                                coins=["BTC"], data_dir=data_dir)
            self.assertTrue(s1["changed"])
            R.save_state(state_path, state)
            with open(state_path, "rb") as fh:
                first_bytes = fh.read()
            s2 = R.run_oos_step(state, oos_start_ms=BASE_T, as_of="2026-12-08",
                                coins=["BTC"], data_dir=data_dir)
            self.assertFalse(s2["changed"])
            self.assertEqual(s2["bars_processed"], 0)
            # A no-op run must not rewrite the file: bytes identical.
            R.save_state(state_path, state)
            with open(state_path, "rb") as fh:
                second_bytes = fh.read()
            self.assertEqual(first_bytes, second_bytes)

    def test_state_totals_aggregate(self):
        # The synthetic frame fires the hammer trade (and a dow
        # short — the frame spans a Wednesday 23:00); this test
        # checks aggregation consistency, not strategy behaviour.
        full = _hammer_frame()
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = os.path.join(tmp, "candles")
            os.makedirs(data_dir)
            self._write_csv(data_dir, full)
            state = R.new_state(oos_start_ms=BASE_T)
            R.run_oos_step(state, oos_start_ms=BASE_T, as_of="2026-12-08",
                           coins=["BTC"], data_dir=data_dir)
            totals = R.state_totals(state)
            self.assertEqual(totals["by_strategy"]["hammer"]["trades"], 1)
            book_fills = sum(len(b["fills"]) for b in state["books"].values())
            self.assertEqual(totals["fills"], book_fills)
            net_sum = sum(s["net_pnl_usd"] for s in totals["by_strategy"].values())
            self.assertAlmostEqual(totals["combined"]["net_pnl_usd"], net_sum)


if __name__ == "__main__":
    unittest.main()
