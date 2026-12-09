"""Flow gate v2 — weekly cross-sectional top-wallet flow gate.

Batch 59's DAILY flow gate failed (it destroyed
``day_of_week_effect`` and halved ``hammer``). The ledger's
research review #7 proposed the daily/weekly cross-sectional
version; this package tests the WEEKLY version: the same
15-vault universe, the same fill-signing rules, the same gate
rule (longs only when weekly flow z > 0, shorts only when
z < 0), now on a trailing-7-day aggregate flow z-score.

Paper/backtest only. Nothing here touches live execution.

Run from the repo root, e.g.::

    python3 strategies/flow_gate_v2/run_backtest_v2.py --use-cache

See README.md for the routine and CALIBRATION.md for the
definitions, the fetch procedure, and the limitations.
"""

from strategies.flow_gate_v2.flow_weekly import (
    COINS,
    END_MS,
    INCREMENT_END_MS,
    INCREMENT_START_MS,
    START_MS,
    TRAILING_WEEKS,
    WINDOW_DAYS,
    Z_THRESHOLD,
    curl_post,
    fetch_fills_paged_curl,
    fetch_increment,
    load_weekly_flows,
    merge_increment,
    save_weekly_flows,
    weekly_flow_z,
    weekly_flows,
)
from strategies.flow_gate_v2.gate_weekly import apply_weekly_flow_gate

__all__ = [
    "COINS",
    "END_MS",
    "INCREMENT_END_MS",
    "INCREMENT_START_MS",
    "START_MS",
    "TRAILING_WEEKS",
    "WINDOW_DAYS",
    "Z_THRESHOLD",
    "apply_weekly_flow_gate",
    "curl_post",
    "fetch_fills_paged_curl",
    "fetch_increment",
    "load_weekly_flows",
    "merge_increment",
    "save_weekly_flows",
    "weekly_flow_z",
    "weekly_flows",
]
