"""Winner volume gate (batch 64): high-volume-regime gating
(trailing-24h mean volume > expanding median) of the registry
winners (day_of_week_effect + hammer). Gate pre-registered in
CALIBRATION.md; reported two-sided if low-volume entries win.
Paper only."""

from strategies.winner_volume_gate import regime

__all__ = ["regime"]
