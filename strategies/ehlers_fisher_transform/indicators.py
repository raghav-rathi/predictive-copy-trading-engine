"""Inverse Fisher Transform of RSI(5) indicators (John Ehlers).

Ehlers, "Using the Fisher Transform", Stocks & Commodities Nov 2002,
and "The Inverse Fisher Transform", May 2004.

    Value1 = 0.1 * (RSI(close, 5) - 50)          (RSI centred on zero)
    Value2 = WMA(Value1, 9)                      (linearly-weighted MA,
                                                  newest bar weight 9)
    IFish  = (exp(2*Value2) - 1) / (exp(2*Value2) + 1) = tanh(Value2)

IFish lives in [-1, 1]. RSI(5) is a fast oscillator, so Value1 swings
hard; the 9-bar WMA smooths it and the tanh squashes the result into
a bounded oscillator that spends most of its time pinned near +-1
with sharp transitions through zero — the crossings of +-0.5 are the
trade triggers.

Columns:

    rsi_5    -- Wilder RSI(5) of close
    value1   -- 0.1 * (rsi_5 - 50)
    value2   -- WMA-9 of value1
    ifish    -- tanh(value2), in [-1, 1]
    atr      -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i only.
The first valid row is bar 8 (base.rsi() fills its leading NaNs
with 0, so value1 is defined from bar 0 and WMA-9 validates at
bar 8); WARMUP is 60 for margin.
"""

import numpy as np
import pandas as pd

from strategies import base as B

RSI_PERIOD = 5
WMA_PERIOD = 9


def wma(s: pd.Series, n: int) -> pd.Series:
    """Linearly-weighted moving average, newest bar weight n."""
    weights = np.arange(1, n + 1, dtype=float)  # oldest 1 ... newest n
    return s.rolling(n, min_periods=n).apply(
        lambda x: float(np.dot(x, weights)) / weights.sum(), raw=True
    )


def add_indicators(df: pd.DataFrame, rsi_period: int = RSI_PERIOD,
                   wma_period: int = WMA_PERIOD) -> pd.DataFrame:
    df = df.copy()
    df["rsi_5"] = B.rsi(df["c"], rsi_period)
    df["value1"] = 0.1 * (df["rsi_5"] - 50.0)
    df["value2"] = wma(df["value1"], wma_period)
    # tanh is exactly (exp(2x)-1)/(exp(2x)+1), numerically stable.
    df["ifish"] = np.tanh(df["value2"].to_numpy(dtype=float))
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
