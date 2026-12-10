"""Carry frontier scan (batch 61) — falsification grid over
trailing-30d funding triggers. See frontier.py / README.md.
Paper only; no live orders."""

from strategies.carry_frontier.frontier import (
    COINS, GATE_MIN_DEPLOYED_DAYS, GATE_NET_APR_TOTAL_PCT,
    POSITIVITY, THRESHOLDS_APR_PCT, WINDOW_END_MS, WINDOW_START_MS,
    evaluate_cell, run_scan, scan_coin, trailing_stats,
)

__all__ = ["COINS", "GATE_MIN_DEPLOYED_DAYS", "GATE_NET_APR_TOTAL_PCT",
           "POSITIVITY", "THRESHOLDS_APR_PCT", "WINDOW_END_MS",
           "WINDOW_START_MS", "evaluate_cell", "run_scan", "scan_coin",
           "trailing_stats"]
