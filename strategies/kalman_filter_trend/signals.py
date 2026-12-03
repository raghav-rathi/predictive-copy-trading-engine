"""Kalman filter trend following signals.

Long entry:  filtered price crosses above its own 20-bar SMA
              AND the close is above the filtered price.
Short entry: filtered price crosses below its own 20-bar SMA
              AND the close is below the filtered price.
Long exit:   close crosses back below the filtered price.
Short exit:  close crosses back above the filtered price.

The entry needs both the filter's own momentum (cross of its
SMA) and price confirmation (close on the filter's side);
the exit is price alone crossing back through the filtered
line, which is faster than waiting for the filter/SMA cross
to reverse.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    kf = df["kalman"]
    sma = df["kalman_sma"]
    c = df["c"]

    cross_up = crossed_above(kf, sma)
    cross_down = crossed_below(kf, sma)

    df["long_entry"] = (cross_up & (c > kf)).fillna(False).astype(bool)
    df["short_entry"] = (cross_down & (c < kf)).fillna(False).astype(bool)
    df["long_exit"] = crossed_below(c, kf).fillna(False).astype(bool)
    df["short_exit"] = crossed_above(c, kf).fillna(False).astype(bool)
    return df
