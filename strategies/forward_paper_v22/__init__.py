"""Forward paper v22 — OOS day 22 thin continuation of v21 (batch 80).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v22 state seeding (read-only from v21) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v22.runner_v22 import (
    BOOK, OOS_DAY, STATE_PATH, V21_STATE_PATH,
    load_or_seed, run_day22, save_state, seed_from_v21,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V21_STATE_PATH",
           "load_or_seed", "run_day22", "save_state", "seed_from_v21"]
