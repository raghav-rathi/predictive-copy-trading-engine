"""Execution-layer A/B + cost-model calibration (batch 57).

Meta-strategy: re-runs three existing signal engines
(day_of_week_effect, hammer, pmo_price_momentum) under three
cost models on the same window, to measure whether the
ledger's registry winners survive cheaper (maker) execution.

This package holds NO signal logic of its own. It imports the
three strategies' indicators/signals/risk modules, overrides
only fee_rate/slippage_rate per cost model, and runs the
shared harness (strategies/backtest.py run_backtest).
"""

__all__ = ["cost_models", "latency", "ab"]
