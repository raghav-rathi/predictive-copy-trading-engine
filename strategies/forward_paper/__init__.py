"""Forward-paper harness for the graduated registry winners.

Batch 57's execution A/B graduated ``day_of_week_effect`` and
``hammer`` to forward paper: both survive the maker-with-adverse-
selection-haircut cost model (9bp round trip). This package replays
those two strategies bar-by-bar on fresh bars, under that cost
model, and appends each completed paper fill to a JSON ledger —
so the next weeks are scored on data the strategies were NOT
selected on.

Design rules:

* Signal logic is REUSED by import from the strategies' own
  modules — nothing is copied. The harness only adds the replay
  loop, the cost model, and the ledger writer.
* No lookahead, structurally: indicators/signals are causal
  functions of bars <= t, and the replay loop at bar i may only
  read signal columns at i-1 and prices at i (entries execute at
  bar i+1's open, exactly like the house backtest harness).
* Positions start FLAT at the window start. Warmup bars before
  the window exist only so indicators (EMA(50), ATR(14)) are warm;
  no trade entered before the window is ever recorded.
* Paper only. Nothing here touches live execution.

Run daily from the repo root, e.g.::

    python3 strategies/forward_paper/run_forward.py \\
        --as-of 2026-12-07 --out strategies/forward_paper/forward_week_ledger.json

See README.md for the daily routine and CALIBRATION.md for the
cost model and the limitations.
"""

from strategies.forward_paper.harness import (
    COST_MODEL,
    STRATEGIES,
    append_fills,
    load_coin,
    prepare_frame,
    replay_coin,
    replay_strategy,
    run_window,
    summarize_fills,
)

__all__ = [
    "COST_MODEL",
    "STRATEGIES",
    "append_fills",
    "load_coin",
    "prepare_frame",
    "replay_coin",
    "replay_strategy",
    "run_window",
    "summarize_fills",
]
