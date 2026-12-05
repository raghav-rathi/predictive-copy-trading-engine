"""Hull Moving Average indicators (Alan Hull, 2005).

HMA(16) = WMA(2*WMA(close, 8) - WMA(close, 16), 4). Derived periods
use INTEGER TRUNCATION exactly as Hull / TA-Lib specify: n/2
truncated (16/2 = 8), sqrt(n) truncated (sqrt(16) = 4). WMA is the
linearly-weighted moving average: the most recent bar in the
window carries weight n, the oldest weight 1.

Columns:

    hma  -- Hull Moving Average(16)
    atr  -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i only.
The first valid HMA value is bar 18 (WMA(16) valid from bar 15,
then a 4-bar WMA of the difference).
"""

import numpy as np
import pandas as pd

from strategies import base as B

N = 16
HALF = N // 2  # 8, integer truncation
SQRT = int(np.sqrt(N))  # 4, integer truncation


def wma(values, n: int):
    """Linearly-weighted MA: newest bar weight n, oldest weight 1.

    NaN for the first n-1 bars. Causal: out[i] uses values[i-n+1..i].
    """
    values = np.asarray(values, dtype=float)
    m = len(values)
    out = np.full(m, np.nan)
    if m < n or n < 1:
        return out
    w = np.arange(1, n + 1, dtype=float)  # oldest 1 ... newest n
    wsum = w.sum()
    conv = np.convolve(values, w[::-1], mode="full")[:m]
    out[n - 1 :] = conv[n - 1 :] / wsum
    return out


def hma(close, n: int = N):
    """Hull Moving Average with integer-truncated derived periods."""
    close = np.asarray(close, dtype=float)
    half = n // 2
    sq = int(np.sqrt(n))
    w_half = wma(close, half)
    w_full = wma(close, n)
    diff = 2.0 * w_half - w_full
    return wma(diff, sq)


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    # Pass the module constants explicitly so a sweep can override N
    # (a default-arg binding would freeze the shipped value at import).
    df["hma"] = hma(df["c"].to_numpy(dtype=float), N)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
