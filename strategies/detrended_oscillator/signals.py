"""Detrended Price Oscillator (DPO) signals.

Long entry:  DPO crosses above 0.
Short entry: DPO crosses below 0.
Long exit:   DPO crosses below 0 (the opposite zero cross).
Short exit:  DPO crosses above 0 (the opposite zero cross).

The zero cross is the whole thesis: DPO above zero means price
is above its centred 20-bar trend (cycle up), below zero means
the cycle has turned down. Entries and exits are the same
cross, opposite directions — a trade is held exactly while
DPO stays on its side of zero.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    dpo = df["dpo"]

    cross_up = crossed_above(dpo, 0)
    cross_down = crossed_below(dpo, 0)

    df["long_entry"] = cross_up.fillna(False).astype(bool)
    df["short_entry"] = cross_down.fillna(False).astype(bool)
    df["long_exit"] = cross_down.fillna(False).astype(bool)
    df["short_exit"] = cross_up.fillna(False).astype(bool)
    return df
