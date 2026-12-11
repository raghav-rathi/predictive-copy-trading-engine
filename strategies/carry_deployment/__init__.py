"""Always-on funding-carry deployment-risk audit (batch 62).
See deployment.py / README.md. Paper only; no live orders."""

from strategies.carry_deployment.deployment import (
    audit_series, evaluate_gate, negative_streaks, run_audit,
)
from strategies.carry_deployment.risk import COINS, WINDOW_END_MS, WINDOW_START_MS

__all__ = ["COINS", "WINDOW_END_MS", "WINDOW_START_MS", "audit_series",
           "evaluate_gate", "negative_streaks", "run_audit"]
