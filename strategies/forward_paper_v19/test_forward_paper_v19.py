"""Synthetic tests for forward_paper_v19. No cache, no network,
no reads of the real v18 state (fake state in a temp file)."""

import json
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

import pandas as pd

from strategies.forward_paper_v2 import runner_v2 as R2
from strategies.forward_paper_v19 import risk as RK
from strategies.forward_paper_v19 import runner_v19 as R19

H = 3_600_000
T0 = 1798203600000  # v18 watermark bar 2026-12-25T13:00:00Z


def fake_v19_state():
    books = {}
    for slug in R2.STRATEGIES:
        for coin in R2.COINS:
            b = R2.new_book(slug, coin)
            b["last_processed_t"] = T0
            books[f"{slug}|{coin}"] = b
    books["hammer|HYPE"]["equity"] = 9874.28
    books["hammer|HYPE"]["fills"] = [{
        "strategy": "hammer", "coin": "HYPE", "side": "long",
        "entry_t": T0 - 20 * H, "exit_t": T0 - 16 * H,
        "entry_price": 60.0, "exit_price": 58.0, "qty": 57.0,
        "gross_pnl_usd": -114.0, "fees_usd": 3.0, "net_pnl_usd": -117.0,
        "bars_held": 4, "exit_reason": "stop",
    }]
    books["day_of_week_effect|ETH"]["position"] = {
        "side": "short", "entry": 1509.5, "qty": 2.3371,
        "entry_t": T0 - 13 * H, "stop": 1513.58, "target": None,
        "atr_v": 21.39, "peak": 1449.4, "entry_idx": 6482,
        "entry_post_idx": 6481, "exit_requested": False,
        "exit_reason": None, "exit_first_request_idx": None,
        "exit_first_request_t": None, "exit_reposts": 0,
    }
    return {"schema_version": R2.STATE_SCHEMA_VERSION,
            "book": "forward_paper_v19", "fill_model": R2.FILL_MODEL,
            "cost_model": "maker_haircut", "round_trip_bp": 9.0,
            "fill_window_bars": 6, "execution": "maker_alo_strict",
            "oos_start": R2.OOS_START_ISO, "oos_start_ms": R2.OOS_START_MS,
            "start_equity_per_book": 10000.0, "seeded_from": "v2",
            "seed_last_processed_t": T0 - 24 * H, "last_updated": None,
            "runs": [{"as_of": "2026-12-25", "bars_processed": 144,
                      "fills_added": 0, "books": {}}],
            "books": books}


def write_tmp(obj):
    fd, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w") as fh:
        json.dump(obj, fh)
    return path


class TestSeed(unittest.TestCase):
    def test_seed_copies_books_position_and_watermark(self):
        path = write_tmp(fake_v19_state())
        self.addCleanup(os.unlink, path)
        state = R19.seed_from_v18(path)
        self.assertEqual(state["book"], "forward_paper_v19")
        self.assertEqual(state["seed_last_processed_t"], T0)
        self.assertEqual(len(state["books"]), 6)
        pos = state["books"]["day_of_week_effect|ETH"]["position"]
        self.assertEqual(pos["side"], "short")
        self.assertEqual(pos["entry"], 1509.5)
        self.assertEqual(len(state["books"]["hammer|HYPE"]["fills"]), 1)

    def test_seed_is_deep_copy_and_source_untouched(self):
        path = write_tmp(fake_v19_state())
        self.addCleanup(os.unlink, path)
        with open(path, "rb") as fh:
            before = fh.read()
        state = R19.seed_from_v18(path)
        state["books"]["hammer|HYPE"]["fills"].clear()
        state["books"]["day_of_week_effect|ETH"]["position"] = None
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), before)
        again = R19.seed_from_v18(path)
        self.assertEqual(len(again["books"]["hammer|HYPE"]["fills"]), 1)
        self.assertIsNotNone(
            again["books"]["day_of_week_effect|ETH"]["position"])

    def test_seed_rejects_touch_fill_and_wrong_cost(self):
        for key, bad_val in (("fill_model", "touch"),
                             ("cost_model", "taker"),
                             ("round_trip_bp", 11.0)):
            bad = fake_v19_state(); bad[key] = bad_val
            path = write_tmp(bad)
            self.addCleanup(os.unlink, path)
            with self.assertRaises(ValueError):
                R19.seed_from_v18(path)

    def test_load_or_seed_existing_v19(self):
        seed_path = write_tmp(fake_v19_state())
        self.addCleanup(os.unlink, seed_path)
        state = R19.seed_from_v18(seed_path)
        fd, state_path = tempfile.mkstemp(suffix=".json"); os.close(fd)
        self.addCleanup(os.unlink, state_path)
        R19.save_state(state_path, state)
        loaded, seeded = R19.load_or_seed(state_path, seed_path)
        self.assertFalse(seeded)
        self.assertEqual(loaded["book"], "forward_paper_v19")


class TestRiskConstants(unittest.TestCase):
    def test_window_is_24_bars(self):
        self.assertEqual(RK.WINDOW_END_MS - RK.WINDOW_START_MS, 24 * H)
        self.assertEqual(RK.EXPECTED_BARS_PER_BOOK, 24)
        self.assertEqual(RK.WINDOW_START_MS, T0 + H)

    def test_validate_invariants(self):
        RK.validate_state_invariants(fake_v19_state())
        bad = fake_v19_state(); bad["books"]["hammer|BTC"]["equity"] = 0.0
        with self.assertRaises(ValueError):
            RK.validate_state_invariants(bad)


class TestRunDay19Gate(unittest.TestCase):
    def _run_with_fake_step(self, step):
        path = write_tmp(fake_v19_state())
        self.addCleanup(os.unlink, path)
        state = R19.seed_from_v18(path)
        with mock.patch.object(R2, "run_oos_step", step):
            return R19.run_day19(state, as_of="2026-12-26")

    def test_idempotent_probe_cumulative_and_mtm(self):
        calls = {"n": 0}
        per_book = {"day_of_week_effect|ETH": {"open_position": {
            "strategy": "day_of_week_effect", "coin": "ETH",
            "side": "short", "entry_price": 1509.5, "qty": 2.3371,
            "entry_t": T0 - 13 * H, "mark_to_market_usd": 154.0}}}

        def fake_step(st, oos_start_ms=None, as_of="", data_dir=None):
            calls["n"] += 1
            if calls["n"] == 1:
                for b in st["books"].values():
                    b["last_processed_t"] = T0 + 24 * H
                return {"changed": True, "bars_processed": 144,
                        "fills_added": 0, "per_book": per_book,
                        "open_positions": [per_book[
                            "day_of_week_effect|ETH"]["open_position"]]}
            return {"changed": False, "bars_processed": 0,
                    "fills_added": 0, "per_book": per_book,
                    "open_positions": []}

        res = self._run_with_fake_step(fake_step)
        self.assertTrue(res["harness_gate"]["pass"])
        self.assertEqual(res["oos_day"], 19)
        self.assertEqual(res["fills_added"], 0)
        self.assertEqual(res["cumulative_oos"]["trades"], 1)
        self.assertAlmostEqual(res["cumulative_oos"]["net_pnl_usd"], -117.0)
        self.assertAlmostEqual(res["open_mtm_total_usd"], 154.0)
        self.assertEqual(res["open_positions_mtm"][0]["book"],
                         "day_of_week_effect|ETH")

    def test_gate_fails_if_rerun_changes(self):
        def bad_step(st, oos_start_ms=None, as_of="", data_dir=None):
            return {"changed": True, "bars_processed": 144,
                    "fills_added": 1, "per_book": {}, "open_positions": []}

        res = self._run_with_fake_step(bad_step)
        self.assertFalse(res["harness_gate"]["pass"])


def frame(n=40, low=99.0):
    df = pd.DataFrame({
        "t": [T0 + i * H for i in range(n)],
        "o": [100.0] * n, "h": [101.0] * n, "l": [low] * n,
        "c": [100.0] * n, "v": [10.0] * n,
    })
    for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
        df[col] = False
    return df


RISK = SimpleNamespace(
    atr_window=14, fee_rate=0.00015, slippage_rate=0.0003,
    trail_atr_mult=0.0, max_hold_bars=0, allow_longs=True,
    allow_shorts=True, stop_atr_mult=2.0, risk_frac=0.01,
    max_leverage=3.0, target_atr_mult=0.0)


class TestNoLookaheadStrictFill(unittest.TestCase):
    """Inherited v2 replay: signal at bar close, fill next bar at
    earliest, and only on strict trade-through."""

    def test_fill_is_next_bar_not_signal_bar(self):
        df = frame()
        df.loc[20, "long_entry"] = True
        res = R2.replay_coin_alo_strict(df, RISK, "BTC", "hammer",
                                        start_idx=0, warmup=0,
                                        as_of="2026-12-26")
        self.assertIsNotNone(res["position"])
        self.assertEqual(res["position"]["entry_t"], T0 + 21 * H)
        self.assertEqual(res["position"]["entry"], 100.0)

    def test_touch_only_never_fills(self):
        df = frame(low=100.0)  # low == limit: touch, not through
        df.loc[20, "long_entry"] = True
        res = R2.replay_coin_alo_strict(df, RISK, "BTC", "hammer",
                                        start_idx=0, warmup=0,
                                        as_of="2026-12-26")
        self.assertIsNone(res["position"])
        self.assertEqual(res["stats"]["entries_posted"], 1)
        self.assertEqual(res["stats"]["entries_filled"], 0)
        self.assertEqual(res["stats"]["entries_cancelled"], 1)


if __name__ == "__main__":
    unittest.main()
