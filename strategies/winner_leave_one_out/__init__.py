"""Winner leave-one-out (batch 62): concentration audit of the winners.

Meta-unit, no signal logic of its own. Pools the closed trades of
day_of_week_effect + hammer (maker-haircut 9bp RT) and asks whether
the combined net survives removing any single coin, entry weekday,
or entry month, and how much of it the top-5/top-10 trades carry.
Gate pre-registered in CALIBRATION.md. Paper only.
"""

from strategies.winner_leave_one_out import concentration

__all__ = ["concentration"]
