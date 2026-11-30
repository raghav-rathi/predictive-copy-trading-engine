"""Upside-Gap Two Crows indicators.

Steve Nison, Japanese Candlestick Charting Techniques (1991),
ch. 6: the Upside-Gap Two Crows is a bearish reversal
pattern. Per-bar columns:

    sma20   -- SMA(20) of close (uptrend filter, exit level)
    atr14   -- Wilder ATR(14) (first-candle body-size test)

No lookahead: SMA(20) uses closes through bar i, ATR(14)
is Wilder smoothing over true ranges through bar i.
"""

import pandas as pd

from strategies import base as B

SMA_N = 20
ATR_N = 14


def add_indicators(
    df: pd.DataFrame, sma_n: int = SMA_N, atr_n: int = ATR_N
) -> pd.DataFrame:
    df = df.copy()
    df["sma20"] = B.sma(df["c"], sma_n)
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
