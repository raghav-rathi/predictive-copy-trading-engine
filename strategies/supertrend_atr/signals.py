"""Supertrend signals.

Long entry:  the state flips to up (dir -1 -> +1), edge-based.
Short entry: the state flips to down (dir +1 -> -1), edge-based.
Long exit:   the state flips to down (same bar as a short entry).
Short exit:  the state flips to up (same bar as a long entry).

Entries and exits can never coincide on the same side: a long
entry needs a flip to up, a long exit needs a flip to down.
All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    d = df["supertrend_dir"].to_numpy(dtype=float)
    prev = np.concatenate([[np.nan], d[:-1]])
    flip_up = (d == 1) & (prev == -1)
    flip_down = (d == -1) & (prev == 1)

    df["long_entry"] = flip_up.astype(bool)
    df["short_entry"] = flip_down.astype(bool)
    df["long_exit"] = flip_down.astype(bool)
    df["short_exit"] = flip_up.astype(bool)
    return df
