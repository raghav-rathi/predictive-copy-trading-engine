"""Execution-layer A/B v2 + cost-model calibration (batch 59).

Ledger experiment #5, second pass. Batch 57 ran day_of_week_effect,
hammer and pmo_price_momentum under taker / maker-naive / maker-haircut
on the window ending 2026-12-06 and graduated dow + hammer (pmo
marginal). This unit re-runs the same three engines, unchanged, on the
batch-59 extended window (ending 2026-12-08 14:00 UTC), and closes the
measurement gap batch 57 left open: a stdlib-only WebSocket client
against wss://api.hyperliquid.xyz/ws (subscribe-only, never places
orders) that measures subscribe-to-first-message time and the
server-timestamp vs local-receipt delay distribution.

Paper only. Nothing here touches live execution.
"""

from strategies.execution_ab_v2 import ab, cost_models, latency

__all__ = ["ab", "cost_models", "latency"]
