"""Forward paper v12 — OOS day 12 thin continuation of v11 (batch 70).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v12 state seeding (read-only from v11) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v12.runner_v12 import (
    BOOK, OOS_DAY, STATE_PATH, V11_STATE_PATH,
    load_or_seed, run_day12, save_state, seed_from_v11,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V11_STATE_PATH",
           "load_or_seed", "run_day12", "save_state", "seed_from_v11"]
