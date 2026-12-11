"""Funding-at-entry overlay diagnostic for dow+hammer (batch 62).
See overlay.py / README.md. Diagnostic only; paper only."""

from strategies.funding_overlay_winners.overlay import (
    analyse, annotate_trades, bucket, evaluate_gate, gated, paid_rate, summarise,
)
from strategies.funding_overlay_winners.risk import (
    COINS, PAID_THRESHOLD_PER_HOUR, WINDOW_END_MS, WINDOW_START_MS,
)

__all__ = ["COINS", "PAID_THRESHOLD_PER_HOUR", "WINDOW_END_MS",
           "WINDOW_START_MS", "analyse", "annotate_trades", "bucket",
           "evaluate_gate", "gated", "paid_rate", "summarise"]
