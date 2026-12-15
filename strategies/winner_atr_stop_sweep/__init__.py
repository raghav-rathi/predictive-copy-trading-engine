"""winner_atr_stop_sweep (batch 66): stop_atr_mult sweep on the
pooled dow+hammer book. Paper only. See CALIBRATION.md for the
pre-registered gate and the in-sample selection caveat."""

from strategies.winner_atr_stop_sweep import atr_stop

__all__ = ["atr_stop"]
