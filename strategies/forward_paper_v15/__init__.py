"""Forward paper v15 — OOS day 15 thin continuation of v14 (batch 73).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v15 state seeding (read-only from v14) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v15.runner_v15 import (
    BOOK, OOS_DAY, STATE_PATH, V14_STATE_PATH,
    load_or_seed, run_day15, save_state, seed_from_v14,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V14_STATE_PATH",
           "load_or_seed", "run_day15", "save_state", "seed_from_v14"]
