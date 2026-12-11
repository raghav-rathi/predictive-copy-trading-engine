"""Risk sizing / Kelly (batch 62): sizing diagnostic on winner trades.

Meta-unit, no signal logic; not double-counted as a strategy.
Computes Kelly multipliers from the combined day_of_week_effect +
hammer per-trade return series and bootstraps growth/ruin at
current and fractional-Kelly sizes. Gate pre-registered in
CALIBRATION.md. Paper only.
"""

from strategies.risk_sizing_kelly import kelly

__all__ = ["kelly"]
