"""Forward paper v17 — OOS day 17 thin continuation of v16 (batch 75).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v17 state seeding (read-only from v16) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v17.runner_v17 import (
    BOOK, OOS_DAY, STATE_PATH, V16_STATE_PATH,
    load_or_seed, run_day17, save_state, seed_from_v16,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V16_STATE_PATH",
           "load_or_seed", "run_day17", "save_state", "seed_from_v16"]
