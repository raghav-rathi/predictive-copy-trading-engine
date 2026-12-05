"""Inverse Fisher Transform signals.

Always-in flip system on +-0.5 crossings of IFish:

Long entry:  IFish crosses above +0.5 (edge-based, first bar only).
Short entry: IFish crosses below -0.5 (edge-based, first bar only).
Long exit:   IFish crosses below -0.5 (the short-entry bar).
Short exit:  IFish crosses above +0.5 (the long-entry bar).

The exit of one side is the entry of the other, so the harness
flips the position on the same bar (exit at bar i+1 open, then
entry at bar i+1 open). The harness 2xATR stop / 2.5xATR trail
also applies. Max hold 120 bars.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

LEVEL = 0.5


def add_signals(df: pd.DataFrame, level: float = LEVEL) -> pd.DataFrame:
    df = df.copy()
    x = df["ifish"].to_numpy(dtype=float)

    above = x > level
    below = x < -level
    above_prev = np.concatenate([[False], above[:-1]])
    below_prev = np.concatenate([[False], below[:-1]])

    cross_up = above & ~above_prev
    cross_dn = below & ~below_prev

    df["long_entry"] = cross_up.astype(bool)
    df["short_entry"] = cross_dn.astype(bool)
    df["long_exit"] = cross_dn.astype(bool)
    df["short_exit"] = cross_up.astype(bool)
    return df
