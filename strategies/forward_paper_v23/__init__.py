"""Forward paper v23 — OOS day 23 thin continuation of v22 (batch 81).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v23 state seeding (read-only from v22) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v23.runner_v23 import (
    BOOK, OOS_DAY, STATE_PATH, V22_STATE_PATH,
    load_or_seed, run_day23, save_state, seed_from_v22,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V22_STATE_PATH",
           "load_or_seed", "run_day23", "save_state", "seed_from_v22"]
