"""EMA crossover with trend filter signals.

Long entry:  EMA(9) crosses above EMA(21) AND close > EMA(50).
Short entry: EMA(9) crosses below EMA(21) AND close < EMA(50).
Long exit:   EMA(9) crosses below EMA(21) (no filter on exits).
Short exit:  EMA(9) crosses above EMA(21) (no filter on exits).

The EMA(50) filter applies to entries only: once a trade is
on, the opposite fast/slow cross is the whole exit thesis —
waiting for price to also break the trend line would let a
reversal run too far. A cross against the trend is ignored
entirely (no entry, no exit implication).

This differs from ema_cross (plain fast/slow cross, no filter):
in a choppy range the trend filter vetoes counter-trend crosses
that the plain system would trade.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    fast = df["ema_fast"]
    slow = df["ema_slow"]
    trend = df["ema_trend"]
    c = df["c"]

    cross_up = crossed_above(fast, slow)
    cross_down = crossed_below(fast, slow)

    df["long_entry"] = (cross_up & (c > trend)).fillna(False).astype(bool)
    df["short_entry"] = (cross_down & (c < trend)).fillna(False).astype(bool)
    df["long_exit"] = cross_down.fillna(False).astype(bool)
    df["short_exit"] = cross_up.fillna(False).astype(bool)
    return df
