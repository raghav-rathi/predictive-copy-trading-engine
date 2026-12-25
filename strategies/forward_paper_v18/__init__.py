"""Forward paper v18 — OOS day 18 thin continuation of v17 (batch 76).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v18 state seeding (read-only from v17) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v18.runner_v18 import (
    BOOK, OOS_DAY, STATE_PATH, V17_STATE_PATH,
    load_or_seed, run_day18, save_state, seed_from_v17,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V17_STATE_PATH",
           "load_or_seed", "run_day18", "save_state", "seed_from_v17"]
