"""Ease of Movement signals.

Smoothed EOM (EMA(14) of the raw Arms value) crossing zero:

    long_entry  -- smoothed EOM crosses above 0
    short_entry -- smoothed EOM crosses below 0
    long_exit   -- smoothed EOM crosses below 0 (same bar as a
                   short entry; the harness exits first)
    short_exit  -- smoothed EOM crosses above 0 (same bar as a
                   long entry)

The harness executes a signal on bar i at bar i+1's open.
A zero cross is a level cross, so a flat stretch of EOM
sitting exactly at 0 does not re-fire: crossed_above /
crossed_below require a strict sign change between
consecutive bars.

Signal columns are boolean, no NaN, no lookahead.
"""

import pandas as pd

from strategies import base as B


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    eom = df["eom"]
    cross_up = B.crossed_above(eom, 0)
    cross_down = B.crossed_below(eom, 0)
    df["long_entry"] = cross_up
    df["short_entry"] = cross_down
    df["long_exit"] = cross_down
    df["short_exit"] = cross_up
    return df
