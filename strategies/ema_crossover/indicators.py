"""EMA crossover with trend filter indicators.

Three exponential moving averages (adjust=False, min_periods=n,
as in strategies/base.py ema):

    ema_fast  -- EMA(9), the trigger line
    ema_slow  -- EMA(21), the signal line
    ema_trend -- EMA(50), the trend filter

A fast/slow cross is only tradable when price agrees with the
slower trend: longs need the close above EMA(50), shorts need
it below. This is what separates the system from the plain
ema_cross strategy (fast/slow cross, no filter).

Columns:

    ema_fast / ema_slow / ema_trend -- the three EMAs
    atr -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i
only. EMA(9) is NaN until 9 bars, EMA(21) until 21 bars,
EMA(50) until 50 bars.
"""

import pandas as pd

from strategies import base as B

FAST = 9
SLOW = 21
TREND = 50


def add_indicators(df: pd.DataFrame, fast: int = FAST, slow: int = SLOW,
                   trend: int = TREND) -> pd.DataFrame:
    df = df.copy()
    df["ema_fast"] = B.ema(df["c"], fast)
    df["ema_slow"] = B.ema(df["c"], slow)
    df["ema_trend"] = B.ema(df["c"], trend)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
