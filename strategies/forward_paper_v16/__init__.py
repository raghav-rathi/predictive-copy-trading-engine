"""Forward paper v16 — OOS day 16 thin continuation of v15 (batch 74).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v16 state seeding (read-only from v15) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v16.runner_v16 import (
    BOOK, OOS_DAY, STATE_PATH, V15_STATE_PATH,
    load_or_seed, run_day16, save_state, seed_from_v15,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V15_STATE_PATH",
           "load_or_seed", "run_day16", "save_state", "seed_from_v15"]
