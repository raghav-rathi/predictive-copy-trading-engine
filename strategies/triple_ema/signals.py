"""Triple Exponential Moving Average (TEMA) signals.

Long entry:  TEMA(21) crosses above TEMA(50) AND close > TEMA(100).
Short entry: TEMA(21) crosses below TEMA(50) AND close < TEMA(100).
Long exit:   TEMA(21) crosses below TEMA(50) (no filter on exits).
Short exit:  TEMA(21) crosses above TEMA(50) (no filter on exits).

The TEMA(100) filter applies to entries only, mirroring the
ema_crossover layout: once a trade is on, the opposite fast/slow
cross is the whole exit thesis. A cross against the trend is
ignored entirely.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    fast = df["tema_fast"]
    slow = df["tema_slow"]
    trend = df["tema_trend"]
    c = df["c"]

    cross_up = crossed_above(fast, slow)
    cross_down = crossed_below(fast, slow)

    df["long_entry"] = (cross_up & (c > trend)).fillna(False).astype(bool)
    df["short_entry"] = (cross_down & (c < trend)).fillna(False).astype(bool)
    df["long_exit"] = cross_down.fillna(False).astype(bool)
    df["short_exit"] = cross_up.fillna(False).astype(bool)
    return df
