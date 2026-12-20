"""Forward paper v13 — OOS day 13 thin continuation of v12 (batch 71).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v13 state seeding (read-only from v12) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v13.runner_v13 import (
    BOOK, OOS_DAY, STATE_PATH, V12_STATE_PATH,
    load_or_seed, run_day13, save_state, seed_from_v12,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V12_STATE_PATH",
           "load_or_seed", "run_day13", "save_state", "seed_from_v12"]
