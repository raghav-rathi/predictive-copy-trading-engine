"""Synthetic tests for forward_paper_v3. No cache, no network,
no reads of the real v2 state (fake state in a temp file)."""

import json
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

import pandas as pd

from strategies.forward_paper_v2 import runner_v2 as R2
from strategies.forward_paper_v3 import runner_v3 as R3

H = 3_600_000
T0 = 1796821200000  # v2 watermark 2026-12-09T13:00:00Z


def fake_v2_state():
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
    return {"schema_version": R2.STATE_SCHEMA_VERSION,
            "book": "forward_paper_v2", "fill_model": R2.FILL_MODEL,
            "cost_model": "maker_haircut", "round_trip_bp": 9.0,
            "fill_window_bars": 6, "execution": "maker_alo_strict",
            "oos_start": R2.OOS_START_ISO, "oos_start_ms": R2.OOS_START_MS,
            "start_equity_per_book": 10000.0, "seeded_from": "v1",
            "seed_last_processed_t": T0 - 24 * H, "last_updated": None,
            "runs": [{"as_of": "2026-12-09", "bars_processed": 144,
                      "fills_added": 1, "books": {}}],
            "books": books}


def write_tmp(obj):
    fd, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w") as fh:
        json.dump(obj, fh)
    return path


class TestSeed(unittest.TestCase):
    def test_seed_copies_books_and_watermark(self):
        path = write_tmp(fake_v2_state())
        self.addCleanup(os.unlink, path)
        state = R3.seed_from_v2(path)
        self.assertEqual(state["book"], "forward_paper_v3")
        self.assertEqual(state["seed_last_processed_t"], T0)
        self.assertEqual(len(state["books"]), 6)
        self.assertEqual(state["books"]["hammer|HYPE"]["equity"], 9874.28)
        self.assertEqual(len(state["books"]["hammer|HYPE"]["fills"]), 1)

    def test_seed_is_deep_copy_and_source_untouched(self):
        path = write_tmp(fake_v2_state())
        self.addCleanup(os.unlink, path)
        with open(path, "rb") as fh:
            before = fh.read()
        state = R3.seed_from_v2(path)
        state["books"]["hammer|HYPE"]["fills"].clear()
        state["books"]["hammer|HYPE"]["equity"] = 1.0
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), before)
        again = R3.seed_from_v2(path)
        self.assertEqual(len(again["books"]["hammer|HYPE"]["fills"]), 1)

    def test_seed_rejects_touch_fill_state(self):
        bad = fake_v2_state(); bad["fill_model"] = "touch"
        path = write_tmp(bad)
        self.addCleanup(os.unlink, path)
        with self.assertRaises(ValueError):
            R3.seed_from_v2(path)

    def test_load_or_seed_existing_v3(self):
        seed_path = write_tmp(fake_v2_state())
        self.addCleanup(os.unlink, seed_path)
        state = R3.seed_from_v2(seed_path)
        fd, state_path = tempfile.mkstemp(suffix=".json"); os.close(fd)
        self.addCleanup(os.unlink, state_path)
        R3.save_state(state_path, state)
        loaded, seeded = R3.load_or_seed(state_path, seed_path)
        self.assertFalse(seeded)
        self.assertEqual(loaded["book"], "forward_paper_v3")


class TestRunDay3Gate(unittest.TestCase):
    def test_idempotent_probe_and_cumulative(self):
        path = write_tmp(fake_v2_state())
        self.addCleanup(os.unlink, path)
        state = R3.seed_from_v2(path)
        calls = {"n": 0}

        def fake_step(st, oos_start_ms=None, as_of="", data_dir=None):
            calls["n"] += 1
            if calls["n"] == 1:
                for b in st["books"].values():
                    b["last_processed_t"] = T0 + 24 * H
                return {"changed": True, "bars_processed": 144,
                        "fills_added": 0, "per_book": {},
                        "open_positions": []}
            return {"changed": False, "bars_processed": 0,
                    "fills_added": 0, "per_book": {}, "open_positions": []}

        with mock.patch.object(R2, "run_oos_step", fake_step):
            res = R3.run_day3(state, as_of="2026-12-10")
        self.assertTrue(res["harness_gate"]["pass"])
        self.assertTrue(res["harness_gate"]["idempotent_rerun"])
        self.assertEqual(res["fills_added"], 0)
        self.assertEqual(res["cumulative_oos"]["trades"], 1)
        self.assertAlmostEqual(res["cumulative_oos"]["net_pnl_usd"], -117.0)

    def test_gate_fails_if_rerun_changes(self):
        path = write_tmp(fake_v2_state())
        self.addCleanup(os.unlink, path)
        state = R3.seed_from_v2(path)

        def bad_step(st, oos_start_ms=None, as_of="", data_dir=None):
            return {"changed": True, "bars_processed": 144,
                    "fills_added": 1, "per_book": {}, "open_positions": []}

        with mock.patch.object(R2, "run_oos_step", bad_step):
            res = R3.run_day3(state, as_of="2026-12-10")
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
                                        as_of="2026-12-10")
        self.assertIsNotNone(res["position"])
        self.assertEqual(res["position"]["entry_t"], T0 + 21 * H)
        self.assertEqual(res["position"]["entry"], 100.0)

    def test_touch_only_never_fills(self):
        df = frame(low=100.0)  # low == limit: touch, not through
        df.loc[20, "long_entry"] = True
        res = R2.replay_coin_alo_strict(df, RISK, "BTC", "hammer",
                                        start_idx=0, warmup=0,
                                        as_of="2026-12-10")
        self.assertIsNone(res["position"])
        self.assertEqual(res["stats"]["entries_posted"], 1)
        self.assertEqual(res["stats"]["entries_filled"], 0)
        self.assertEqual(res["stats"]["entries_cancelled"], 1)


if __name__ == "__main__":
    unittest.main()
