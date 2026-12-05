"""Hull Moving Average trend signals.

Long entry:  close above HMA AND HMA rising (HMA > HMA[1]) — fire
             on the first bar both conditions become true (edge-based).
Short entry: close below HMA AND HMA falling (HMA < HMA[1]) — mirror.
Long exit:   HMA stops rising (HMA <= HMA[1]).
Short exit:  HMA stops falling (HMA >= HMA[1]).

Entries and exits can never coincide: an entry needs the HMA
strictly moving in the trade's direction, an exit needs it flat
or moving the other way.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    h = df["hma"].to_numpy(dtype=float)
    c = df["c"].to_numpy(dtype=float)
    prev = np.concatenate([[np.nan], h[:-1]])

    rising = h > prev
    falling = h < prev
    long_cond = (c > h) & rising
    short_cond = (c < h) & falling

    long_prev = np.concatenate([[False], long_cond[:-1]])
    short_prev = np.concatenate([[False], short_cond[:-1]])

    df["long_entry"] = (long_cond & ~long_prev).astype(bool)
    df["short_entry"] = (short_cond & ~short_prev).astype(bool)
    df["long_exit"] = (h <= prev).astype(bool)
    df["short_exit"] = (h >= prev).astype(bool)
    return df
