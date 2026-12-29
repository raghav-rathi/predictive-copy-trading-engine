"""carry_basket_weighting_sweep (batch 80): equal vs
funding-proportional vs inverse-volatility weighting of the
always-on funding-carry basket, net of rebalancing turnover.

Paper only. See CALIBRATION.md for the pre-registered gate."""

from strategies.carry_basket_weighting_sweep import weighting_sweep

__all__ = ["weighting_sweep"]
