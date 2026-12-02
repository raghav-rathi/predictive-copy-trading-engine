"""Williams %R signals.

Long entry:  %R crosses above -80 (turning out of oversold).
Short entry: %R crosses below -20 (turning out of overbought).
Long exit:   %R reaches -20 or higher (level: back to overbought).
Short exit:  %R reaches -80 or lower (level: back to oversold).

Entries are edge-based (a cross of the level); exits are
level-based (any bar at/inside the opposite extreme). Crosses use
shift comparisons (as in strategies/ema_cross). NaN comparisons
are False, so no signal fires before %R exists. Signals are
boolean, no NaN, no lookahead: a signal on bar i uses only data
through bar i's close, and the harness executes at bar i+1's open.
"""

import pandas as pd

from strategies import base as B

OVERSOLD = -80
OVERBOUGHT = -20


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    r = df["williams_r"]
    df["long_entry"] = B.crossed_above(r, OVERSOLD).fillna(False).astype(bool)
    df["short_entry"] = B.crossed_below(r, OVERBOUGHT).fillna(False).astype(bool)
    df["long_exit"] = (r >= OVERBOUGHT).fillna(False).astype(bool)
    df["short_exit"] = (r <= OVERSOLD).fillna(False).astype(bool)
    return df
