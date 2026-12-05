"""MESA Adaptive Moving Average signals.

Long entry:  MAMA crosses above FAMA (edge-based, first bar only).
Short entry: MAMA crosses below FAMA (edge-based, first bar only).
Long exit:   MAMA crosses below FAMA (the short-entry bar).
Short exit:  MAMA crosses above FAMA (the long-entry bar).

The exit of one side is the entry of the other, so the harness
flips the position on the same bar (exit at bar i+1 open, then
entry at bar i+1 open). The harness 2xATR stop / 2.5xATR trail
also applies. Max hold 120 bars.

All conditions read bar-i values; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    m = df["mama"].to_numpy(dtype=float)
    f = df["fama"].to_numpy(dtype=float)

    above = m > f
    below = m < f
    above_prev = np.concatenate([[False], above[:-1]])
    below_prev = np.concatenate([[False], below[:-1]])

    cross_up = above & ~above_prev
    cross_dn = below & ~below_prev

    df["long_entry"] = cross_up.astype(bool)
    df["short_entry"] = cross_dn.astype(bool)
    df["long_exit"] = cross_dn.astype(bool)
    df["short_exit"] = cross_up.astype(bool)
    return df
