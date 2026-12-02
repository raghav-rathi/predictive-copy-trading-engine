"""Slow Stochastic crossover signals.

Long entry:  slow %K crosses above %D while slow %K < 20 (bullish
    cross out of oversold territory).
Short entry: slow %K crosses below %D while slow %K > 80 (bearish
    cross out of overbought territory).
Long exit:   slow %K crosses below %D (the opposite cross).
Short exit:  slow %K crosses above %D.

Crosses use shift comparisons (as in strategies/ema_cross). NaN
comparisons are False, so no signal fires before both lines exist.
Signals are boolean, no NaN, no lookahead: a cross on bar i uses
only data through bar i's close, and the harness executes at bar
i+1's open.
"""

import pandas as pd

from strategies import base as B

OVERSOLD = 20
OVERBOUGHT = 80


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    k = df["stoch_k"]
    d = df["stoch_d"]
    cross_up = B.crossed_above(k, d)
    cross_down = B.crossed_below(k, d)
    df["long_entry"] = (cross_up & (k < OVERSOLD)).fillna(False).astype(bool)
    df["short_entry"] = (cross_down & (k > OVERBOUGHT)).fillna(False).astype(bool)
    df["long_exit"] = cross_down.fillna(False).astype(bool)
    df["short_exit"] = cross_up.fillna(False).astype(bool)
    return df
