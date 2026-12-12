"""Cost curve for the winners (batch 63): breakeven RT cost.

Fine round-trip cost sweep (0..30bp primary grid) on the pooled
day_of_week_effect + hammer book, breakeven by interpolation with
a pre-registered bracket extension, reconciled against batch 61's
45.44bp cost_breakeven print. Gate pre-registered in
CALIBRATION.md: PASS iff combined breakeven >= 15bp. Paper only.
"""

from strategies.cost_curve_winners import curve

__all__ = ["curve"]
