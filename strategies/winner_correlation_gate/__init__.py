"""Winner correlation gate (batch 64): diversified-regime gating
(mean pairwise BTC/ETH/HYPE rho below expanding median) of the
registry winners (day_of_week_effect + hammer). Gate
pre-registered in CALIBRATION.md; reported two-sided if
high-correlation entries win. Paper only."""

from strategies.winner_correlation_gate import regime

__all__ = ["regime"]
