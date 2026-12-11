"""Selection correction (batch 62): multiple-testing audit of the winners.

Meta-unit, no signal logic of its own. Batch 61 (winner_placebo) found
combined sign-flip p ~= 0.0011 for the registry winners
(day_of_week_effect + hammer) -- but those winners were selected from
hundreds of strategies tried on overlapping data. This unit asks what
that p-value is worth after correcting for the search: expected false
positives, Bonferroni- and BH-adjusted p-values at 100/300/678 trials,
and a seeded best-of-N null simulation of the max t-statistic.

Diagnostic on the same dow+hammer trade set as winner_placebo /
winner_subperiod -- NOT double-counted as new alpha. Gate
pre-registered in CALIBRATION.md. Paper only.
"""

from strategies.selection_correction import correction

__all__ = ["correction"]
