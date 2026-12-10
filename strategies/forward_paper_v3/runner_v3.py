"""Forward paper v3 — OOS day 3, thin continuation of v2 (batch 61).

Same book as v1/v2: graduated ``day_of_week_effect`` + ``hammer``
on BTC/ETH/HYPE, $10k per (strategy, coin) book, OOS clock from
2026-12-07T14:00:00Z, strict trade-through ALO fills, 9bp
maker-with-adverse-selection-haircut round trip.

v3 deliberately re-implements NOTHING of the replay engine. It
imports ``strategies.forward_paper_v2.runner_v2`` (strict replay,
state totals) and ``maker_fill_v2`` (fill rule + cost model) and
adds only:

  * seeding v3's OWN state file (``forward_week_ledger_v3.json``)
    read-only from v2's state — books, fills, stats, pending
    orders and watermarks deep-copied verbatim, v2 file never
    written;
  * one ``run_oos_step`` over bars after the v2 watermark
    (2026-12-09T13:00:00Z -> 2026-12-10T13:00:00Z, 24 bars/book);
  * a harness-integrity check: re-running the same step on a deep
    copy must change nothing (idempotent, no double-counted fills).

Gate (pre-registered): harness integrity only — idempotent rerun,
no lookahead (signal posts at bar close, earliest fill next bar;
inherited from v2's replay and unit-tested here), watermark
monotonic. OOS PnL at n=1 trade is evidence accumulation, NOT a
pass/fail verdict on the winners.

Paper only. No network (latency measurement is an opt-in flag in
the runner script, off by default), no live orders.
"""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path

from strategies.forward_paper_v2 import runner_v2 as R2
from strategies.forward_paper_v2.maker_fill_v2 import (
    COST_MODEL, MAX_FILL_BARS, ROUND_TRIP_BP,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
V2_STATE_PATH = (REPO_ROOT / "strategies" / "forward_paper_v2"
                 / "forward_week_ledger_v2.json")
STATE_PATH = Path(__file__).resolve().parent / "forward_week_ledger_v3.json"
BOOK = "forward_paper_v3"
OOS_DAY = 3


def seed_from_v2(v2_path: str | Path = V2_STATE_PATH) -> dict:
    """Build fresh v3 state by deep-copying v2's state (read-only).

    Validates the fill model / schema so a v1 (touch-fill) state
    can never be silently continued under strict-fill accounting.
    """
    with open(v2_path, "r", encoding="utf-8") as fh:
        v2 = json.load(fh)
    if v2.get("schema_version") != R2.STATE_SCHEMA_VERSION:
        raise ValueError(f"v2 state schema_version "
                         f"{v2.get('schema_version')} != {R2.STATE_SCHEMA_VERSION}")
    if v2.get("fill_model") != R2.FILL_MODEL:
        raise ValueError(f"v2 state fill_model {v2.get('fill_model')!r} "
                         f"!= {R2.FILL_MODEL!r}")
    state = copy.deepcopy(v2)
    state["book"] = BOOK
    state["seeded_from"] = "strategies/forward_paper_v2/forward_week_ledger_v2.json"
    watermarks = [int(b["last_processed_t"]) for b in state["books"].values()
                  if b.get("last_processed_t") is not None]
    state["seed_last_processed_t"] = max(watermarks) if watermarks else None
    return state


def load_or_seed(state_path: str | Path = STATE_PATH,
                 seed_path: str | Path = V2_STATE_PATH) -> tuple[dict, bool]:
    """(state, seeded_now). Existing v3 state is loaded via v2's
    validating loader (same schema/fill model); a missing file
    seeds from v2 read-only."""
    state_path = Path(state_path)
    if state_path.exists():
        state = R2.load_state(state_path)
        if state.get("book") != BOOK:
            raise ValueError(f"state {state_path} book {state.get('book')!r} "
                             f"!= {BOOK!r}")
        return state, False
    return seed_from_v2(seed_path), True


def save_state(path: str | Path, state: dict) -> None:
    R2.save_state(path, state)


def _sanitize(obj):
    """JSON-safe copy: inf/nan -> None (PF with no losses)."""
    if isinstance(obj, float):
        return obj if obj == obj and abs(obj) != float("inf") else None
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize(v) for v in obj]
    return obj


def run_day3(state: dict, as_of: str = "2026-12-10",
             data_dir: str | Path = R2.DATA_DIR) -> dict:
    """Advance the book over fresh bars; verify idempotency on a copy.

    Mutates `state` (caller saves iff summary['changed']). The
    idempotency probe runs the identical step on a deep copy of
    the post-step state and must report changed=False, 0 fills.
    """
    before = {k: b.get("last_processed_t") for k, b in state["books"].items()}
    summary = R2.run_oos_step(state, oos_start_ms=R2.OOS_START_MS,
                              as_of=as_of, data_dir=data_dir)
    probe = copy.deepcopy(state)
    probe_summary = R2.run_oos_step(probe, oos_start_ms=R2.OOS_START_MS,
                                    as_of=as_of, data_dir=data_dir)
    idempotent = (not probe_summary["changed"]
                  and probe_summary["fills_added"] == 0
                  and probe_summary["bars_processed"] == 0)
    after = {k: b.get("last_processed_t") for k, b in state["books"].items()}
    monotonic = all(after[k] is not None and (before[k] is None
                                             or after[k] >= before[k])
                    for k in after)
    totals = R2.state_totals(state)
    combined = totals["combined"]
    return _sanitize({
        "oos_day": OOS_DAY,
        "as_of": as_of,
        "oos_start": R2.OOS_START_ISO,
        "fill_model": R2.FILL_MODEL,
        "cost_model": COST_MODEL.name,
        "round_trip_bp": ROUND_TRIP_BP,
        "fill_window_bars": MAX_FILL_BARS,
        "seed_last_processed_t": state.get("seed_last_processed_t"),
        "changed": summary["changed"],
        "bars_processed": summary["bars_processed"],
        "fills_added": summary["fills_added"],
        "per_book": summary["per_book"],
        "open_positions": summary["open_positions"],
        "cumulative_oos": {
            "trades": combined["trades"],
            "net_pnl_usd": combined["net_pnl_usd"],
            "gross_pnl_usd": combined["gross_pnl_usd"],
            "total_fees_usd": combined["total_fees_usd"],
            "win_rate": combined["win_rate"],
            "profit_factor": combined["profit_factor"],
            "by_strategy": totals["by_strategy"],
            "books": totals["books"],
        },
        "harness_gate": {
            "idempotent_rerun": bool(idempotent),
            "watermark_monotonic": bool(monotonic),
            "pass": bool(idempotent and monotonic),
            "note": "Gate is harness integrity only. OOS PnL at this "
                    "trade count is evidence accumulation, not a "
                    "pass/fail verdict on dow+hammer.",
        },
    })
