"""Williams Fractal breakout signals.

Long entry:  close crosses above the most recent confirmed
              up-fractal high.
Short entry: close crosses below the most recent confirmed
              down-fractal low.
Long exit:   close crosses below the most recent confirmed
              down-fractal low (the opposite fractal break).
Short exit:  close crosses above the most recent confirmed
              up-fractal high.

Entries are edge-based (crossed_above / crossed_below): a
close that merely sits above the last fractal high does not
re-enter. Fractal levels only move when a new fractal
confirms, so a level jump by itself can never manufacture a
cross — the close must actually move through the level.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    up = df["last_up_frac"]
    dn = df["last_down_frac"]

    break_up = crossed_above(c, up)
    break_down = crossed_below(c, dn)

    df["long_entry"] = break_up.fillna(False).astype(bool)
    df["short_entry"] = break_down.fillna(False).astype(bool)
    df["long_exit"] = break_down.fillna(False).astype(bool)
    df["short_exit"] = break_up.fillna(False).astype(bool)
    return df
