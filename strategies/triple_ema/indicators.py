"""Triple Exponential Moving Average (TEMA) indicators.

TEMA(n) = 3*EMA(n) - 3*EMA(EMA(n)) + EMA(EMA(EMA(n)))
(Patrick Mulloy), built on strategies/base.py ema
(adjust=False, min_periods=n).

    tema_fast  -- TEMA(21), the trigger line
    tema_slow  -- TEMA(50), the signal line
    tema_trend -- TEMA(100), the trend filter
    atr        -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i
only. Each EMA level needs n bars of valid input, so
TEMA(n) is NaN until bar 3n-3: TEMA(100) until 297 bars.
"""

import pandas as pd

from strategies import base as B

FAST = 21
SLOW = 50
TREND = 100


def tema(c, n: int):
    e1 = B.ema(c, n)
    e2 = B.ema(e1, n)
    e3 = B.ema(e2, n)
    return 3 * e1 - 3 * e2 + e3


def add_indicators(df: pd.DataFrame, fast: int = FAST, slow: int = SLOW,
                   trend: int = TREND) -> pd.DataFrame:
    df = df.copy()
    df["tema_fast"] = tema(df["c"], fast)
    df["tema_slow"] = tema(df["c"], slow)
    df["tema_trend"] = tema(df["c"], trend)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
