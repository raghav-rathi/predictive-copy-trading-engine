"""Forward paper v5 — OOS day 5 thin continuation of v4 (batch 63).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v5 state seeding (read-only from v4) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v5.runner_v5 import (
    BOOK, OOS_DAY, STATE_PATH, V4_STATE_PATH,
    load_or_seed, run_day5, save_state, seed_from_v4,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V4_STATE_PATH",
           "load_or_seed", "run_day5", "save_state", "seed_from_v4"]
