"""Three River Bottom signals (long only).

The harness executes a signal on bar i at bar i+1's open,
so long_entry fires on the bar the third river closes; the
long is entered at the next bar's open.

    long_entry  -- three_river_bottom completes on bar i AND
                   in_decline (c1's close below SMA(20)).
    long_exit   -- the close crosses below SMA(20) (the trend
                   filter exit -- the decline resumes).
    short_entry / short_exit -- always False (long only).

Signal columns are boolean, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

from strategies.base import crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    n = len(df)

    pattern = df["three_river_bottom"].fillna(False)
    decline = df["in_decline"].fillna(False)
    long_entry = (pattern & decline).to_numpy(bool)
    long_exit = crossed_below(df["c"], df["sma20"]).fillna(False).to_numpy(bool)

    df["long_entry"] = long_entry
    df["short_entry"] = np.zeros(n, dtype=bool)
    df["long_exit"] = long_exit
    df["short_exit"] = np.zeros(n, dtype=bool)
    return df
