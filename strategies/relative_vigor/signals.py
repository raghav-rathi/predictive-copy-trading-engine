"""Relative Vigor Index (RVI) signals.

Long entry:  RVI crosses above its signal line while RVI < 0
              (a bullish cross while vigor is still negative).
Short entry: RVI crosses below its signal line while RVI > 0
              (a bearish cross while vigor is still positive).
Long exit:   RVI crosses below its signal line.
Short exit:  RVI crosses above its signal line.

The level filter is the point of the system: a cross that
happens while RVI is already on the trade's side (e.g. RVI
crossing up while already positive) is a late, crowded
signal and is not traded. Exits are the bare opposite cross
— once in, any cross against the position closes it.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    rvi = df["rvi"]
    sig = df["rvi_signal"]

    cross_up = crossed_above(rvi, sig)
    cross_down = crossed_below(rvi, sig)

    df["long_entry"] = (cross_up & (rvi < 0)).fillna(False).astype(bool)
    df["short_entry"] = (cross_down & (rvi > 0)).fillna(False).astype(bool)
    df["long_exit"] = cross_down.fillna(False).astype(bool)
    df["short_exit"] = cross_up.fillna(False).astype(bool)
    return df
