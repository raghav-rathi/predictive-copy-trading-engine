"""Detrended Price Oscillator (DPO) indicators.

DPO = close - SMA(20) shifted back 11 bars (20/2 + 1). The shift
centres the moving average on the current bar, removing the trend
component so the oscillator measures the pure cycle: DPO above 0
means price is above its own centred trend, below 0 the reverse.

Columns:

    dpo_sma -- SMA(20) of close, shifted back 11 bars
    dpo     -- close - dpo_sma
    atr     -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i
only. SMA(20) is NaN until 20 bars; shifted back 11, DPO is
NaN until bar 30.
"""

import pandas as pd

from strategies import base as B

SMA_N = 20
SHIFT = SMA_N // 2 + 1  # 11


def add_indicators(df: pd.DataFrame, sma_n: int = SMA_N,
                   shift: int | None = None) -> pd.DataFrame:
    df = df.copy()
    if shift is None:
        shift = sma_n // 2 + 1
    df["dpo_sma"] = B.sma(df["c"], sma_n).shift(shift)
    df["dpo"] = df["c"] - df["dpo_sma"]
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
