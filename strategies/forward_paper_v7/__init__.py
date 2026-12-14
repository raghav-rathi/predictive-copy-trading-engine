"""Forward paper v7 — OOS day 7 thin continuation of v6 (batch 65).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v7 state seeding (read-only from v6) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v7.runner_v7 import (
    BOOK, OOS_DAY, STATE_PATH, V6_STATE_PATH,
    load_or_seed, run_day7, save_state, seed_from_v6,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V6_STATE_PATH",
           "load_or_seed", "run_day7", "save_state", "seed_from_v6"]
