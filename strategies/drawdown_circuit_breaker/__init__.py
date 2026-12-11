"""Drawdown circuit breaker (batch 62): entry-halt overlay diagnostic.

Meta-unit, no signal logic; not double-counted as a strategy.
Halts new day_of_week_effect + hammer entries after realized
portfolio drawdown breaches a threshold, for a cooldown, over a
pre-registered grid. Gate in CALIBRATION.md. Paper only.
"""

from strategies.drawdown_circuit_breaker import breaker

__all__ = ["breaker"]
