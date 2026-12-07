"""Unit tests for the forward-paper harness. No network access.

Run from repo root:
    python3 -m unittest discover -s strategies/forward_paper -t .

The load-bearing tests are the no-lookahead proofs:
* signals computed on a truncated frame agree with the full-frame
  signals on the shared prefix (for both strategies + the cascade
  overlay) — a future bar cannot change a past signal;
* replaying a truncated frame yields exactly the closed trades of
  the full replay whose exit falls inside the truncation.
"""

import json
import os
import tempfile
import unittest
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from strategies.backtest import run_backtest
from strategies.cascade_standaside import signals as casc_sig
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.execution_ab.cost_models import MAKER_HAIRCUT, with_costs
from strategies.forward_paper import harness as H
from strategies.hammer import signals as ham_sig

HOUR_MS = 3_600_000


def _ms(year, month, day, hour=0):
    return int(datetime(year, month, day, hour,
                        tzinfo=timezone.utc).timestamp() * 1000)


# Sunday 2026-11-29 00:00 UTC — a dow week starts here (Sun 23:00
# long-entry signal, Mon 00:00 execution, Mon 23:00 exit signal).
SUNDAY_MS = _ms(2026, 11, 29)


def _frame(n_bars=120, price=100.0, drift=0.0, volume=100.0,
           start_ms=SUNDAY_MS):
    """Deterministic 1h bars: flat range 10, optional linear drift."""
    t = np.arange(n_bars, dtype=np.int64) * HOUR_MS + start_ms
    c = price + drift * np.arange(n_bars, dtype=float)
    return pd.DataFrame({
        "t": t,
        "o": c.astype(float),
        "h": (c + 5.0).astype(float),
        "l": (c - 5.0).astype(float),
        "c": c.astype(float),
        "v": np.full(n_bars, float(volume)),
    })


def _cascade_bar(df, i, o, h, l, c, v):
    df.loc[i, ["o", "h", "l", "c", "v"]] = [o, h, l, c, v]
    return df


def _dow_frame(n_bars=120, **kw):
    from strategies.day_of_week_effect import indicators as dowe_ind
    return dowe_sig.add_signals(dowe_ind.add_indicators(_frame(n_bars, **kw)))


def _hammer_trade_frame(n_bars=130):
    """Deterministic frame with exactly one completed hammer long.

    Bars 0-59 drift gently down (EMA(50) sits above closes); bar 60
    is a hammer shape (close below EMA); bar 61 confirms
    (close > high[60]) so the long enters at bar 62's open; bar 70
    is an opposite shape and bar 71 closes below its low, so the
    long exits at bar 72's open. One fill, long, entry ~97.5,
    exit 89.0.
    """
    df = _frame(n_bars, price=100.0, drift=-0.05)
    df.loc[60, ["o", "h", "l", "c"]] = [95.0, 96.0, 80.0, 94.5]
    df.loc[61, ["o", "h", "l", "c"]] = [94.5, 98.0, 94.0, 97.5]
    df.loc[62, ["o", "h", "l", "c"]] = [97.5, 98.0, 97.0, 98.0]
    for i in range(63, 70):
        df.loc[i, ["o", "h", "l", "c"]] = [98.0 + 0.4 * (i - 62), 103.0, 97.0, 98.0 + 0.4 * (i - 62)]
    df.loc[70, ["o", "h", "l", "c"]] = [101.0, 102.0, 90.0, 100.5]
    df.loc[71, ["o", "h", "l", "c"]] = [100.0, 101.0, 88.0, 89.0]
    df.loc[72, ["o", "h", "l", "c"]] = [89.0, 90.0, 88.5, 89.5]
    for i in range(73, n_bars):
        df.loc[i, ["o", "h", "l", "c"]] = [89.5, 94.5, 84.5, 89.5]
    from strategies.hammer import indicators as ham_ind
    return ham_sig.add_signals(ham_ind.add_indicators(df))


class TestHaircutCostModel(unittest.TestCase):
    def test_haircut_model_is_9bp_round_trip(self):
        self.assertEqual(MAKER_HAIRCUT.name, "maker_haircut")
        self.assertAlmostEqual(MAKER_HAIRCUT.fee_rate, 0.00015)
        self.assertAlmostEqual(MAKER_HAIRCUT.slippage_rate, 0.0003)
        self.assertAlmostEqual(MAKER_HAIRCUT.round_trip_bp, 9.0)
        self.assertIs(H.COST_MODEL, MAKER_HAIRCUT)

    def test_flat_dow_trade_pays_exactly_9bp(self):
        # Flat $100 bars, ATR(14) = 10 exactly (all true ranges are
        # 10). Monday long: entry Mon 00:00 @ $100, exit Tue 00:00
        # @ $100. Sizing: risk $100 on a $20 stop -> $500 notional,
        # qty 5. Fees must be 0.045% * ($500 + $500) = $0.45, i.e.
        # 9bp of the $500 round-trip notional; gross 0, net -$0.45.
        df = _dow_frame(60)
        risk = with_costs(H.STRATEGIES["day_of_week_effect"]["risk"],
                          MAKER_HAIRCUT)
        res = H.replay_coin(df, risk, "BTC", "day_of_week_effect",
                            start_idx=0, as_of="2026-12-07", cascade=False)
        self.assertEqual(len(res["fills"]), 1)
        f = res["fills"][0]
        self.assertEqual(f["side"], "long")
        self.assertAlmostEqual(f["entry_price"], 100.0)
        self.assertAlmostEqual(f["exit_price"], 100.0)
        self.assertAlmostEqual(f["qty"], 5.0)
        self.assertAlmostEqual(f["gross_pnl_usd"], 0.0)
        self.assertAlmostEqual(f["fees_usd"], 0.45, places=6)
        self.assertAlmostEqual(f["net_pnl_usd"], -0.45, places=6)
        self.assertEqual(f["cost_model"], "maker_haircut")
        self.assertAlmostEqual(f["round_trip_bp"], 9.0)
        self.assertEqual(f["exit_reason"], "signal")

    def test_net_is_gross_minus_fees_on_a_winning_trade(self):
        # Upward drift: the Monday long wins; net must equal gross
        # minus the haircut fees, and fees must be 0.045% of the
        # entry + exit notionals.
        df = _dow_frame(60, drift=0.5)
        risk = with_costs(H.STRATEGIES["day_of_week_effect"]["risk"],
                          MAKER_HAIRCUT)
        res = H.replay_coin(df, risk, "BTC", "day_of_week_effect",
                            start_idx=0, as_of="2026-12-07", cascade=False)
        self.assertEqual(len(res["fills"]), 1)
        f = res["fills"][0]
        self.assertGreater(f["gross_pnl_usd"], 0.0)
        expect_fees = 0.00045 * (f["entry_price"] * f["qty"]
                                 + f["exit_price"] * f["qty"])
        self.assertAlmostEqual(f["fees_usd"], expect_fees, places=6)
        self.assertAlmostEqual(f["net_pnl_usd"],
                               f["gross_pnl_usd"] - f["fees_usd"], places=6)


class TestNoLookahead(unittest.TestCase):
    def test_dow_signals_prefix_identical(self):
        full = _dow_frame(200)
        cut = _dow_frame(100)
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertTrue(
                (full[col].to_numpy(dtype=bool)[:100]
                 == cut[col].to_numpy(dtype=bool)).all(),
                f"{col} changed when later bars were added")

    def test_hammer_signals_prefix_identical(self):
        full = _hammer_trade_frame(200)
        cut = _hammer_trade_frame(100)
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertTrue(
                (full[col].to_numpy(dtype=bool)[:100]
                 == cut[col].to_numpy(dtype=bool)).all(),
                f"{col} changed when later bars were added")

    def test_cascade_overlay_signals_prefix_identical(self):
        full = casc_sig.add_signals(_frame(200), underlying="hammer")
        cut = casc_sig.add_signals(_frame(100), underlying="hammer")
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertTrue(
                (full[col].to_numpy(dtype=bool)[:100]
                 == cut[col].to_numpy(dtype=bool)).all(),
                f"{col} changed when later bars were added")

    def test_replay_prefix_consistency(self):
        # Replaying a truncated frame must yield exactly the closed
        # trades of the full replay whose exit falls inside the
        # truncation. A signal that needs a future bar cannot fire
        # early, and a trade cannot exit on a bar that does not
        # exist yet.
        for slug, frame_fn in (("day_of_week_effect", lambda: _dow_frame(200)),
                               ("hammer", lambda: _hammer_trade_frame(130))):
            df = frame_fn()
            risk = with_costs(H.STRATEGIES[slug]["risk"], MAKER_HAIRCUT)
            full = H.replay_coin(df, risk, "BTC", slug, start_idx=0,
                                 as_of="2026-12-07", cascade=False)
            self.assertGreater(len(full["fills"]), 0,
                               f"{slug}: crafted frame produced no fills")
            k = 100
            cut = H.replay_coin(df.iloc[:k].copy(), risk, "BTC", slug,
                                start_idx=0, as_of="2026-12-07",
                                cascade=False)
            expect = [f for f in full["fills"]
                      if f["exit_t"] <= int(df["t"].iloc[k - 1])]
            self.assertEqual(
                [(f["entry_t"], f["exit_t"], f["side"]) for f in cut["fills"]],
                [(f["entry_t"], f["exit_t"], f["side"]) for f in expect],
                f"{slug}: truncated replay diverged from full replay")

    def test_future_bar_cannot_create_an_earlier_trade(self):
        # The crafted hammer frame has exactly one fill: entered at
        # bar 62, exited at bar 72. Truncating at bar 70 (before the
        # exit signal bar 71 exists) must yield ZERO fills — the
        # trade is still open — and truncating at bar 80 must yield
        # the identical fill. The exit cannot be manufactured from
        # bars that do not exist yet.
        df = _hammer_trade_frame(130)
        risk = with_costs(H.STRATEGIES["hammer"]["risk"], MAKER_HAIRCUT)
        full = H.replay_coin(df, risk, "BTC", "hammer", start_idx=0,
                             as_of="2026-12-07", cascade=False)
        self.assertEqual(len(full["fills"]), 1)
        self.assertEqual(full["fills"][0]["side"], "long")
        self.assertAlmostEqual(full["fills"][0]["entry_price"], 97.5)
        self.assertAlmostEqual(full["fills"][0]["exit_price"], 89.0)
        cut_early = H.replay_coin(df.iloc[:70].copy(), risk, "BTC", "hammer",
                                  start_idx=0, as_of="2026-12-07",
                                  cascade=False)
        self.assertEqual(cut_early["fills"], [])
        self.assertIsNotNone(cut_early["open_position"])
        cut_late = H.replay_coin(df.iloc[:80].copy(), risk, "BTC", "hammer",
                                 start_idx=0, as_of="2026-12-07",
                                 cascade=False)
        self.assertEqual(len(cut_late["fills"]), 1)
        self.assertEqual(cut_late["fills"][0]["entry_t"],
                         full["fills"][0]["entry_t"])
        self.assertEqual(cut_late["fills"][0]["exit_t"],
                         full["fills"][0]["exit_t"])
        self.assertAlmostEqual(cut_late["fills"][0]["net_pnl_usd"],
                               full["fills"][0]["net_pnl_usd"], places=6)


class TestCascadeOverlay(unittest.TestCase):
    def test_cascade_vetoes_the_monday_long(self):
        # Cascade bar Sunday 20:00 (bar 20); the Monday-long entry
        # signal fires Sunday 23:00 (bar 23), inside the 6-bar
        # stand-aside window. Without the overlay the long is
        # taken; with it, the leg is skipped entirely.
        df = _frame(60)
        df = _cascade_bar(df, 20, o=100.0, h=140.0, l=60.0, c=135.0, v=300.0)
        risk = with_costs(H.STRATEGIES["day_of_week_effect"]["risk"],
                          MAKER_HAIRCUT)
        from strategies.day_of_week_effect import indicators as dowe_ind
        base_df = dowe_sig.add_signals(dowe_ind.add_indicators(df))
        no_overlay = H.replay_coin(base_df, risk, "BTC",
                                   "day_of_week_effect", start_idx=0,
                                   as_of="2026-12-07", cascade=False)
        with_overlay = H.replay_coin(
            casc_sig.add_signals(df, underlying="day_of_week_effect"),
            risk, "BTC", "day_of_week_effect", start_idx=0,
            as_of="2026-12-07", cascade=True)
        self.assertEqual(len(no_overlay["fills"]), 1)
        self.assertEqual(len(with_overlay["fills"]), 0)

    def test_overlay_never_exits_a_position(self):
        # The overlay only vetoes entries: a position opened before
        # any cascade keeps its normal signal exit.
        df = _frame(130, drift=0.2)
        risk = with_costs(H.STRATEGIES["day_of_week_effect"]["risk"],
                          MAKER_HAIRCUT)
        res = H.replay_coin(
            casc_sig.add_signals(df, underlying="day_of_week_effect"),
            risk, "BTC", "day_of_week_effect", start_idx=0,
            as_of="2026-12-07", cascade=True)
        # No cascade bars in this frame, so the overlay changes
        # nothing: the Monday long + Thursday short both trade.
        self.assertEqual(len(res["fills"]), 2)


class TestLedger(unittest.TestCase):
    def test_append_is_idempotent_and_schema_complete(self):
        df = _dow_frame(60)
        risk = with_costs(H.STRATEGIES["day_of_week_effect"]["risk"],
                          MAKER_HAIRCUT)
        res = H.replay_coin(df, risk, "BTC", "day_of_week_effect",
                            start_idx=0, as_of="2026-12-07", cascade=False)
        self.assertEqual(len(res["fills"]), 1)
        required = {"date", "coin", "strategy", "side", "entry_price",
                    "exit_price", "qty", "fees_usd", "net_pnl_usd",
                    "gross_pnl_usd", "entry_t", "exit_t", "cost_model",
                    "round_trip_bp", "cascade", "as_of", "exit_reason"}
        self.assertTrue(required.issubset(res["fills"][0].keys()))
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ledger.json")
            first = H.append_fills(path, res["fills"])
            self.assertEqual((first["added"], first["total"]), (1, 1))
            second = H.append_fills(path, res["fills"])
            self.assertEqual((second["added"], second["skipped"],
                              second["total"]), (0, 1, 1))
            with open(path, "r", encoding="utf-8") as fh:
                stored = json.load(fh)
            self.assertEqual(len(stored), 1)
            self.assertEqual(stored[0]["strategy"], "day_of_week_effect")

    def test_open_position_is_not_a_fill(self):
        # Frame ends Monday 12:00, before the Monday-long exit
        # signal (Mon 23:00): the long is open at the window end,
        # so there are 0 fills and 1 open position.
        df = _dow_frame(36)  # Sun 00:00 -> Mon 12:00
        risk = with_costs(H.STRATEGIES["day_of_week_effect"]["risk"],
                          MAKER_HAIRCUT)
        res = H.replay_coin(df, risk, "BTC", "day_of_week_effect",
                            start_idx=0, as_of="2026-12-07", cascade=False)
        self.assertEqual(res["fills"], [])
        self.assertIsNotNone(res["open_position"])
        self.assertEqual(res["open_position"]["side"], "long")


class TestCrossCheckHouseHarness(unittest.TestCase):
    def test_harness_matches_run_backtest(self):
        # Same frame, same haircut risk, same start: the new replay
        # engine must agree with strategies/backtest.py exactly.
        for slug, frame_fn in (("day_of_week_effect", lambda: _dow_frame(200)),
                               ("hammer", lambda: _hammer_trade_frame(130))):
            df = frame_fn()
            risk = with_costs(H.STRATEGIES[slug]["risk"], MAKER_HAIRCUT)
            mine = H.replay_coin(df, risk, "BTC", slug, start_idx=0,
                                 as_of="2026-12-07", cascade=False)
            theirs = run_backtest(df, risk, coin="BTC", interval="1h",
                                  warmup=0, use_funding=False)
            self.assertEqual(len(mine["fills"]), len(theirs.trades),
                             f"{slug}: trade count diverged")
            my_net = sum(f["net_pnl_usd"] for f in mine["fills"])
            th_net = float(theirs.trades["net_pnl"].sum()) if len(theirs.trades) else 0.0
            self.assertAlmostEqual(my_net, th_net, places=6,
                                   msg=f"{slug}: net PnL diverged")
            for f, (_, row) in zip(mine["fills"], theirs.trades.iterrows()):
                self.assertEqual(f["entry_t"], int(row["entry_t"]))
                self.assertEqual(f["exit_t"], int(row["exit_t"]))
                self.assertEqual(f["side"], row["side"])
                self.assertEqual(f["exit_reason"], row["exit_reason"])


class TestRunWindowSyntheticCache(unittest.TestCase):
    def test_run_window_on_synthetic_cache(self):
        # Build a tiny 3-coin candle cache (Nov 25 -> Dec 7) and run
        # the whole daily path: both strategies, both variants.
        with tempfile.TemporaryDirectory() as td:
            for coin in ("BTC", "ETH", "HYPE"):
                df = _frame(312, price=100.0, drift=0.05,
                            start_ms=_ms(2026, 11, 25))
                df.to_csv(os.path.join(td, f"{coin}_1h.csv"), index=False)
            for cascade in (False, True):
                res = H.run_window(as_of="2026-12-07", window_days=7,
                                   warmup_from="2026-11-25",
                                   cascade=cascade, data_dir=td)
                # Window is Dec 1 00:00 -> Dec 7 23:00 = 168 bars/coin
                # (the synthetic cache runs to 23:00, unlike the real
                # cache which caps at 13:00 on Dec 7).
                self.assertEqual(res["bars_replayed"], 168 * 3 * 2)
                self.assertEqual(res["cost_model"], "maker_haircut")
                for slug in ("day_of_week_effect", "hammer"):
                    self.assertIn(slug, res["strategies"])
                    for f in res["strategies"][slug]["fills"]:
                        self.assertEqual(f["cost_model"], "maker_haircut")
                        self.assertEqual(f["cascade"], cascade)
                # dow must have traded the Thursday short in the
                # window on this deterministic cache.
                dow = res["strategies"]["day_of_week_effect"]
                self.assertGreaterEqual(dow["combined"]["trades"], 3)


if __name__ == "__main__":
    unittest.main()
