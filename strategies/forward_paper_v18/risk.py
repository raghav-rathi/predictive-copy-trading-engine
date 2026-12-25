"""Risk / gate constants for forward paper v18 (batch 76, OOS day 18).

The book itself (sizing, stops, exits) is inherited unchanged from
``day_of_week_effect`` + ``hammer`` via the v2 replay engine; this
module pins the accounting invariants v18 must never silently break:
strict trade-through fills, 9bp maker-haircut round trip, the day-18
bar window, and the harness-integrity gate. Paper only.
"""

from __future__ import annotations

OOS_DAY = 18
AS_OF = "2026-12-24"
OOS_START_ISO = "2026-12-07T14:00:00Z"
# Day-18 slice: bars with t in [2026-12-24T14:00Z, 2026-12-25T14:00Z).
# The v17 watermark is the 2026-12-24T13:00Z bar; the cache last bar
# is 2026-12-25T13:00:00Z, so exactly 24 new bars/book are processed.
WINDOW_START_MS = 1798120800000  # 2026-12-24T14:00:00Z
WINDOW_END_MS = 1798207200000    # 2026-12-25T14:00:00Z (exclusive)
EXPECTED_BARS_PER_BOOK = 24

FILL_MODEL = "strict_trade_through"
COST_MODEL_NAME = "maker_haircut"
ROUND_TRIP_BP = 9.0
FILL_WINDOW_BARS = 6
START_EQUITY_PER_BOOK = 10_000.0

GATE_NOTE = (
    "Gate is harness integrity only (idempotent rerun, watermark "
    "monotonic, no lookahead). OOS PnL is evidence accumulation, "
    "not a pass/fail verdict on dow+hammer at this trade count."
)


def validate_state_invariants(state: dict) -> None:
    """Raise if a state dict breaks v18 accounting invariants."""
    if state.get("fill_model") != FILL_MODEL:
        raise ValueError(
            f"fill_model {state.get('fill_model')!r} != {FILL_MODEL!r}")
    if state.get("cost_model") != COST_MODEL_NAME:
        raise ValueError(
            f"cost_model {state.get('cost_model')!r} != {COST_MODEL_NAME!r}")
    if float(state.get("round_trip_bp", -1)) != ROUND_TRIP_BP:
        raise ValueError(
            f"round_trip_bp {state.get('round_trip_bp')!r} != {ROUND_TRIP_BP}")
    if int(state.get("fill_window_bars", -1)) != FILL_WINDOW_BARS:
        raise ValueError(
            f"fill_window_bars {state.get('fill_window_bars')!r} "
            f"!= {FILL_WINDOW_BARS}")
    for key, book in state.get("books", {}).items():
        if float(book.get("equity", 0.0)) <= 0:
            raise ValueError(f"book {key} equity <= 0: {book.get('equity')}")
