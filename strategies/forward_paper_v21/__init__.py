"""Forward paper v21 — OOS day 21 thin continuation of v20 (batch 79).

Reuses v2's strict trade-through replay + 9bp haircut cost model
by import; adds only v21 state seeding (read-only from v20) and a
harness-integrity (idempotency) gate. Paper only."""

from strategies.forward_paper_v21.runner_v21 import (
    BOOK, OOS_DAY, STATE_PATH, V20_STATE_PATH,
    load_or_seed, run_day21, save_state, seed_from_v20,
)

__all__ = ["BOOK", "OOS_DAY", "STATE_PATH", "V20_STATE_PATH",
           "load_or_seed", "run_day21", "save_state", "seed_from_v20"]
