"""Winner subperiod (batch 62): temporal stability of the registry winners.

Meta-unit, no signal logic of its own. Splits the day_of_week_effect +
hammer closed trades (maker-haircut 9bp RT) into split-half, thirds,
and calendar months, plus a rolling 60-day net, per underlying and
combined. Trades are assigned to subperiods by exit time (when the
PnL is realised).

Diagnostic on the same dow+hammer trade set as winner_placebo /
selection_correction -- NOT double-counted as new alpha. Gate
pre-registered in CALIBRATION.md. Paper only.
"""

from strategies.winner_subperiod import subperiod

__all__ = ["subperiod"]
