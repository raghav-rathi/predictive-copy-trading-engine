"""Forward paper v18 — OOS day 18, thin continuation of v17 (batch 76).

Same book as v1–v18: graduated ``day_of_week_effect`` + ``hammer``
on BTC/ETH/HYPE, $10k per (strategy, coin) book, OOS clock from
2026-12-07T14:00:00Z, strict trade-through ALO fills, 9bp
maker-with-adverse-selection-haircut round trip.

v18 re-implements NOTHING of the replay engine. It imports
``strategies.forward_paper_v2.runner_v2`` (strict replay, state
totals) and ``maker_fill_v2`` (fill rule + cost model) and adds only:

  * seeding v18's OWN state file (``forward_week_ledger_v18.json``)
    read-only from v17's state — books, fills, stats, pending orders
    and watermarks deep-copied verbatim, v17 file never written;
  * one ``run_oos_step`` over bars after the v17 watermark
    (2026-12-24T13:00:00Z -> 2026-12-25T13:00:00Z, 24 bars/book,
    i.e. the Dec 24 14:00 -> Dec 25 14:00 UTC window, end excl.);
  * a harness-integrity check: re-running the same step on a deep
    copy must change nothing (idempotent, no double-counted fills);
  * open-position mark-to-market vs each book's last processed
    close, reported separately from realised equity.

Gate (pre-registered): harness integrity only — idempotent rerun,
watermark monotonic, no lookahead (signal posts at bar close,
earliest fill next bar, strict trade-through; inherited from v2's
replay and unit-tested here). This is a forward ledger, not a
pass/fail alpha test: the verdict is the state of OOS evidence
(n closed trades, cumulative PnL), stated honestly.

Paper only. No network, no live orders.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

from strategies.forward_paper_v2 import runner_v2 as R2
from strategies.forward_paper_v2.maker_fill_v2 import (
    COST_MODEL, MAX_FILL_BARS, ROUND_TRIP_BP,
)
from strategies.forward_paper_v18 import risk as RK

REPO_ROOT = Path(__file__).resolve().parents[2]
V17_STATE_PATH = (REPO_ROOT / "strategies" / "forward_paper_v17"
                 / "forward_week_ledger_v17.json")
STATE_PATH = Path(__file__).resolve().parent / "forward_week_ledger_v18.json"
BOOK = "forward_paper_v18"
OOS_DAY = RK.OOS_DAY


def seed_from_v17(v17_path: str | Path = V17_STATE_PATH) -> dict:
    """Build fresh v17 state by deep-copying v17's state (read-only).

    Validates schema / fill model / cost invariants so a touch-fill
    or differently-costed state can never be silently continued
    under strict-fill 9bp-haircut accounting.
    """
    with open(v17_path, "r", encoding="utf-8") as fh:
        v17 = json.load(fh)
    if v17.get("schema_version") != R2.STATE_SCHEMA_VERSION:
        raise ValueError(f"v17 state schema_version "
                         f"{v17.get('schema_version')} != {R2.STATE_SCHEMA_VERSION}")
    RK.validate_state_invariants(v17)
    state = copy.deepcopy(v17)
    state["book"] = BOOK
    state["seeded_from"] = "strategies/forward_paper_v17/forward_week_ledger_v17.json"
    watermarks = [int(b["last_processed_t"]) for b in state["books"].values()
                  if b.get("last_processed_t") is not None]
    state["seed_last_processed_t"] = max(watermarks) if watermarks else None
    return state


def load_or_seed(state_path: str | Path = STATE_PATH,
                 seed_path: str | Path = V17_STATE_PATH) -> tuple[dict, bool]:
    """(state, seeded_now). Existing v18 state is loaded via v2's
    validating loader (same schema/fill model); a missing file
    seeds from v17 read-only."""
    state_path = Path(state_path)
    if state_path.exists():
        state = R2.load_state(state_path)
        if state.get("book") != BOOK:
            raise ValueError(f"state {state_path} book {state.get('book')!r} "
                             f"!= {BOOK!r}")
        RK.validate_state_invariants(state)
        return state, False
    return seed_from_v17(seed_path), True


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


def open_position_mtm(per_book: dict) -> list[dict]:
    """Flatten per-book open positions (with MTM) for reporting."""
    out = []
    for key in sorted(per_book):
        pos = per_book[key].get("open_position")
        if pos:
            out.append({"book": key, **pos})
    return out


def run_day18(state: dict, as_of: str = RK.AS_OF,
             data_dir: str | Path = R2.DATA_DIR) -> dict:
    """Advance the book over fresh bars; verify idempotency on a copy.

    Mutates `state` (caller saves iff summary['changed']). The
    idempotency probe runs the identical step on a deep copy of
    the post-step state and must report changed=False, 0 fills.
    """
    RK.validate_state_invariants(state)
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
    mtm = open_position_mtm(summary["per_book"])
    return _sanitize({
        "oos_day": OOS_DAY,
        "as_of": as_of,
        "oos_start": R2.OOS_START_ISO,
        "window_start_ms": RK.WINDOW_START_MS,
        "window_end_ms_exclusive": RK.WINDOW_END_MS,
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
        "open_positions_mtm": mtm,
        "open_mtm_total_usd": sum(p.get("mark_to_market_usd", 0.0)
                                  for p in mtm),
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
            "note": RK.GATE_NOTE,
        },
    })
