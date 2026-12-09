"""Forward paper v2 — strict-fill OOS day 2 for the graduated winners.

Batch 59's v1 ALO runner fills a resting limit on a TOUCH
(``low <= limit``). Batch 60 tightens the fill to a strict
trade-through (``low < limit`` / ``high > limit``) — a touch
proves only that the price was quoted there, not that a queued
order filled — and replays OOS day 2 (2026-12-08 14:00 UTC ->
2026-12-09 13:00 UTC) from batch 59's state, plus the first
WS order-ack-latency proxy measurement (time-to-first-trade-
message) and a re-check of the ~0.5s VM clock lag.

Paper only. Nothing here touches live execution.

Run daily from the repo root, e.g.::

    python3 strategies/forward_paper_v2/run_forward_v2.py \\
        --as-of 2026-12-09 --measure-latency \\
        --results-out strategies/forward_paper_v2/results.json

See README.md for the daily routine and CALIBRATION.md for the
cost model, the fill rules, and the limitations.
"""

from strategies.forward_paper_v2.maker_fill_v2 import (
    COST_MODEL,
    MAX_FILL_BARS,
    ROUND_TRIP_BP,
    first_fill_bar_strict,
    trades_through_strict,
)
from strategies.forward_paper_v2.runner_v2 import (
    COINS,
    DAY2_END_MS,
    DAY2_START_MS,
    FILL_MODEL,
    OOS_START_ISO,
    OOS_START_MS,
    STRATEGIES,
    load_state,
    replay_coin_alo_strict,
    run_oos_step,
    save_state,
    seed_state,
    state_totals,
)

__all__ = [
    "COINS",
    "COST_MODEL",
    "DAY2_END_MS",
    "DAY2_START_MS",
    "FILL_MODEL",
    "MAX_FILL_BARS",
    "OOS_START_ISO",
    "OOS_START_MS",
    "ROUND_TRIP_BP",
    "STRATEGIES",
    "first_fill_bar_strict",
    "load_state",
    "replay_coin_alo_strict",
    "run_oos_step",
    "save_state",
    "seed_state",
    "state_totals",
    "trades_through_strict",
]
