"""Know Sure Thing (KST) oscillator signals.

Long entry:  KST crosses above its signal line AND KST < 0
             (momentum turning up from below zero).
Short entry: KST crosses below its signal line AND KST > 0
             (momentum turning down from above zero).
Long exit:   KST crosses below its signal line.
Short exit:  KST crosses above its signal line.

Entries are edge-based (the crossing bar only) with the
zero-side condition; exits are the bare opposite cross with
no zero condition — once a trade is on, the cross is the
whole exit thesis.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    kst = df["kst"]
    sig = df["kst_signal"]

    cross_up = crossed_above(kst, sig)
    cross_down = crossed_below(kst, sig)

    df["long_entry"] = (cross_up & (kst < 0)).fillna(False).astype(bool)
    df["short_entry"] = (cross_down & (kst > 0)).fillna(False).astype(bool)
    df["long_exit"] = cross_down.fillna(False).astype(bool)
    df["short_exit"] = cross_up.fillna(False).astype(bool)
    return df
