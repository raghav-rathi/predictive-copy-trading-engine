"""Forward paper v8 — OOS day 8 thin continuation of v7 (batch 66).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v8 state seeding (read-only from v7) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v8.runner_v8 import (
    BOOK, OOS_DAY, STATE_PATH, V7_STATE_PATH,
    load_or_seed, run_day8, save_state, seed_from_v7,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V7_STATE_PATH",
           "load_or_seed", "run_day8", "save_state", "seed_from_v7"]
