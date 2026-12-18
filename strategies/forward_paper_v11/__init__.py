"""Forward paper v11 — OOS day 11 thin continuation of v10 (batch 69).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v11 state seeding (read-only from v10) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v11.runner_v11 import (
    BOOK, OOS_DAY, STATE_PATH, V10_STATE_PATH,
    load_or_seed, run_day11, save_state, seed_from_v10,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V10_STATE_PATH",
           "load_or_seed", "run_day11", "save_state", "seed_from_v10"]
