"""carry_funding_persistence (batch 65): does a 24h funding
persistence trigger predict the next 7d of funding?

Paper only. See CALIBRATION.md for the pre-registered gate."""

from strategies.carry_funding_persistence import persistence

__all__ = ["persistence"]
