"""Piercing line indicators.

Steve Nison, Japanese Candlestick Charting Techniques
(1991); Thomas Bulkowski, Encyclopedia of Candlestick
Charts. Per-bar columns:

    atr14   -- Wilder ATR(14) (sizing via the harness,
               and the prior-bar range filter:
               range >= 0.5 x ATR(14))

No lookahead: ATR(14) uses closes through bar i.
"""

import pandas as pd

from strategies import base as B

ATR_N = 14


def add_indicators(
    df: pd.DataFrame, atr_n: int = ATR_N
) -> pd.DataFrame:
    df = df.copy()
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
