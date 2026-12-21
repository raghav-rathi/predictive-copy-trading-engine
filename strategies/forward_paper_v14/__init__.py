"""Forward paper v14 — OOS day 14 thin continuation of v13 (batch 72).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v14 state seeding (read-only from v13) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v14.runner_v14 import (
    BOOK, OOS_DAY, STATE_PATH, V13_STATE_PATH,
    load_or_seed, run_day14, save_state, seed_from_v13,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V13_STATE_PATH",
           "load_or_seed", "run_day14", "save_state", "seed_from_v13"]
