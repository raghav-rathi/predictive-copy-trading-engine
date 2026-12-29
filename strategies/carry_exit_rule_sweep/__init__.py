"""carry_exit_rule_sweep (batch 80): always-on basket carry
vs trailing-24h-funding exit rules (k=1,3,7 negative days),
net of exit/re-entry round-trip costs.

Paper only. See CALIBRATION.md for the pre-registered gate."""

from strategies.carry_exit_rule_sweep import exit_rule_sweep

__all__ = ["exit_rule_sweep"]
