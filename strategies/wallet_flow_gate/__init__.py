"""Wallet-flow gate: daily cross-sectional top-wallet flow as a gate
on directional entries (batch 59).

Ledger research review #7 — the daily/weekly cross-sectional
version of order-flow imbalance is latency-insensitive and worth
testing as a gate on the registry winners (day_of_week_effect,
hammer). This package is a gate, not a standalone signal engine,
so it does not register a StrategySpec: it imports the two
strategies' own signal functions and vetoes their entries against
the flow z-score (see ``flow.py`` / ``gate.py``).
"""

from strategies.wallet_flow_gate import flow, gate

__all__ = ["flow", "gate"]
