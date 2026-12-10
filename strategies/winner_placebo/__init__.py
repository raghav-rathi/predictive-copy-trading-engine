"""Winner placebo (batch 61): falsification of the registry winners.

Meta-unit, no signal logic of its own. Tests whether the combined
day_of_week_effect + hammer in-sample edge is distinguishable from
luck via (a) sign-flip permutation of closed-trade net PnLs and
(b) entry-time-shift placebos. Gate pre-registered in
CALIBRATION.md. Paper only.
"""

from strategies.winner_placebo import placebo

__all__ = ["placebo"]
