"""Forward paper v6 — OOS day 6 thin continuation of v5 (batch 64).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v6 state seeding (read-only from v5) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v6.runner_v6 import (
    BOOK, OOS_DAY, STATE_PATH, V5_STATE_PATH,
    load_or_seed, run_day6, save_state, seed_from_v5,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V5_STATE_PATH",
           "load_or_seed", "run_day6", "save_state", "seed_from_v5"]
