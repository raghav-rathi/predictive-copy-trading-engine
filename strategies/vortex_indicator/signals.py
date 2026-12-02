"""Vortex Indicator signals with rising-line confirmation.

Long entry:  VI+ crosses above VI- AND VI+ is rising vs the prior bar
             (the new dominant line is strengthening, not just edging
             over on a falling VI-).
Short entry: VI- crosses above VI+ AND VI- is rising vs the prior bar.
Long exit:   VI- crosses above VI+ (the plain cross flips back).
Short exit:  VI+ crosses above VI-.

This is the differentiator vs strategies/vortex, which trades the
plain 14-period cross with no confirmation: there every cross is an
entry, including crosses caused by the opposing line falling rather
than the new leader rising. Here the entry requires the crossing line
itself to be rising, which filters out weak/whipsaw crosses; the
exit keeps the plain cross so a position is not held through a full
reversal while waiting for a confirmed flip.

Signal columns are boolean, no NaN, no lookahead (the harness
executes at the next bar's open).
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    pos = df["vi_plus"]
    neg = df["vi_minus"]
    cross_up = crossed_above(pos, neg).fillna(False)
    cross_dn = crossed_below(pos, neg).fillna(False)
    pos_rising = (pos > pos.shift(1)).fillna(False)
    neg_rising = (neg > neg.shift(1)).fillna(False)
    df["long_entry"] = (cross_up & pos_rising).astype(bool)
    df["short_entry"] = (cross_dn & neg_rising).astype(bool)
    df["long_exit"] = cross_dn.astype(bool)
    df["short_exit"] = cross_up.astype(bool)
    return df
