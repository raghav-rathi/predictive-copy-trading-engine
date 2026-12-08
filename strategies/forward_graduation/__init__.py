"""Forward graduation — maker-execution paper for the graduated winners.

Batch 57's execution A/B graduated ``day_of_week_effect`` and
``hammer`` to forward paper under the maker-with-adverse-selection-
haircut cost model (9bp round trip). ``forward_paper`` replays them
with that cost model but still assumes every signal fills at the
next bar's open. This package removes that assumption: orders are
simulated as ALO (post-only) limits that fill only when a later
bar trades through the limit price within 6 bars, and the daily
paper state lives in ``paper_state.json`` (idempotent, resumable
across days — see ``runner.run_oos_step``).

Paper only. Nothing here touches live execution.

Run daily from the repo root, e.g.::

    python3 strategies/forward_graduation/run_forward.py \\
        --as-of 2026-12-08

Replication check (batch-59 window, house harness vs ALO)::

    python3 strategies/forward_graduation/run_forward.py --replicate \\
        --results-out strategies/forward_graduation/replication_results.json

See README.md for the daily routine and CALIBRATION.md for the
cost model, the fill rules, and the limitations.
"""

from strategies.forward_graduation.maker_fill import (
    COST_MODEL,
    MAX_FILL_BARS,
    ROUND_TRIP_BP,
    first_fill_bar,
    trades_through,
)
from strategies.forward_graduation.runner import (
    COINS,
    OOS_START_ISO,
    OOS_START_MS,
    REPLICATE_END_MS,
    REPLICATE_START_MS,
    STRATEGIES,
    load_state,
    new_state,
    replay_coin_alo,
    replicate_window,
    run_oos_step,
    save_state,
    state_totals,
)

__all__ = [
    "COINS",
    "COST_MODEL",
    "MAX_FILL_BARS",
    "OOS_START_ISO",
    "OOS_START_MS",
    "REPLICATE_END_MS",
    "REPLICATE_START_MS",
    "ROUND_TRIP_BP",
    "STRATEGIES",
    "first_fill_bar",
    "load_state",
    "new_state",
    "replay_coin_alo",
    "replicate_window",
    "run_oos_step",
    "save_state",
    "state_totals",
    "trades_through",
]
