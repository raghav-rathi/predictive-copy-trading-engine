"""Forward paper v20 — OOS day 20 thin continuation of v19 (batch 78).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v20 state seeding (read-only from v19) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v20.runner_v20 import (
    BOOK, OOS_DAY, STATE_PATH, V19_STATE_PATH,
    load_or_seed, run_day20, save_state, seed_from_v19,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V19_STATE_PATH",
           "load_or_seed", "run_day20", "save_state", "seed_from_v19"]
