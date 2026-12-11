"""Forward paper v4 — OOS day 4 thin continuation of v3 (batch 62).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v4 state seeding (read-only from v3) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v4.runner_v4 import (
    BOOK, OOS_DAY, STATE_PATH, V3_STATE_PATH,
    load_or_seed, run_day4, save_state, seed_from_v3,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V3_STATE_PATH",
           "load_or_seed", "run_day4", "save_state", "seed_from_v3"]
