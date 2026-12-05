"""Arnaud Legoux Moving Average trend signals.

Same structure as hma_trend, with ALMA in place of HMA:

Long entry:  close above ALMA AND ALMA rising (ALMA > ALMA[1]) —
             fire on the first bar both conditions become true
             (edge-based).
Short entry: close below ALMA AND ALMA falling — mirror.
Long exit:   ALMA stops rising (ALMA <= ALMA[1]).
Short exit:  ALMA stops falling (ALMA >= ALMA[1]).

Entries and exits can never coincide: an entry needs the ALMA
strictly moving in the trade's direction, an exit needs it flat
or moving the other way.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    a = df["alma"].to_numpy(dtype=float)
    c = df["c"].to_numpy(dtype=float)
    prev = np.concatenate([[np.nan], a[:-1]])

    rising = a > prev
    falling = a < prev
    long_cond = (c > a) & rising
    short_cond = (c < a) & falling

    long_prev = np.concatenate([[False], long_cond[:-1]])
    short_prev = np.concatenate([[False], short_cond[:-1]])

    df["long_entry"] = (long_cond & ~long_prev).astype(bool)
    df["short_entry"] = (short_cond & ~short_prev).astype(bool)
    df["long_exit"] = (a <= prev).astype(bool)
    df["short_exit"] = (a >= prev).astype(bool)
    return df
