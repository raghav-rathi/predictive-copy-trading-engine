"""carry_funding_acf_decay (batch 74): funding-level autocorrelation
decay and half-life per coin and basket.

Paper only. See CALIBRATION.md for the pre-registered gate."""

from strategies.carry_funding_acf_decay import acf_decay

__all__ = ["acf_decay"]
