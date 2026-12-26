"""Forward paper v19 — OOS day 19 thin continuation of v18 (batch 77).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v19 state seeding (read-only from v18) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v19.runner_v19 import (
    BOOK, OOS_DAY, STATE_PATH, V18_STATE_PATH,
    load_or_seed, run_day19, save_state, seed_from_v18,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V18_STATE_PATH",
           "load_or_seed", "run_day19", "save_state", "seed_from_v18"]
