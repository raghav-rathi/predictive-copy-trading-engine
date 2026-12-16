"""Forward paper v9 — OOS day 9 thin continuation of v8 (batch 67).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v9 state seeding (read-only from v8) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v9.runner_v9 import (
    BOOK, OOS_DAY, STATE_PATH, V8_STATE_PATH,
    load_or_seed, run_day9, save_state, seed_from_v8,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V8_STATE_PATH",
           "load_or_seed", "run_day9", "save_state", "seed_from_v8"]
