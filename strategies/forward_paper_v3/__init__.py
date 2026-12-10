"""Forward paper v3 — OOS day 3 thin continuation of v2 (batch 61).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v3 state seeding (read-only from v2) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v3.runner_v3 import (
    BOOK, OOS_DAY, STATE_PATH, V2_STATE_PATH,
    load_or_seed, run_day3, save_state, seed_from_v2,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V2_STATE_PATH",
           "load_or_seed", "run_day3", "save_state", "seed_from_v2"]
