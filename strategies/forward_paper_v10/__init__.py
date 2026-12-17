"""Forward paper v10 — OOS day 10 thin continuation of v9 (batch 68).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v10 state seeding (read-only from v9) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v10.runner_v10 import (
    BOOK, OOS_DAY, STATE_PATH, V9_STATE_PATH,
    load_or_seed, run_day10, save_state, seed_from_v9,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V9_STATE_PATH",
           "load_or_seed", "run_day10", "save_state", "seed_from_v9"]
