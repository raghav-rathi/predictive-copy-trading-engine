"""Relative Vigor Index (RVI, John Ehlers) indicators.

RVI compares the (close - open) range to the (high - low)
range, each smoothed over 10 bars:

    rvi = SMA10(close - open) / SMA10(high - low)

The signal line is a 4-bar weighted moving average of RVI
(weights 1, 2, 3, 4, most recent bar heaviest). A zero
denominator (a bar range of exactly zero over the whole
10-bar window) yields NaN, never a divide-by-zero.

Columns:

    rvi_num    -- SMA10(close - open)
    rvi_den    -- SMA10(high - low)
    rvi        -- the index (NaN until 10 bars)
    rvi_signal -- 4-bar WMA of RVI (NaN until 13 bars)
    atr -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses OHLC through bar i
only.
"""

import numpy as np
import pandas as pd

from strategies import base as B

SMOOTH = 10
SIGNAL_N = 4


def _wma(x: np.ndarray) -> float:
    """Weighted moving average, weights 1..n (oldest -> newest)."""
    if np.isnan(x).any():
        return np.nan
    w = np.arange(1, len(x) + 1, dtype=float)
    return float(np.dot(x, w) / w.sum())


def add_indicators(df: pd.DataFrame, smooth: int = SMOOTH,
                   signal_n: int = SIGNAL_N) -> pd.DataFrame:
    df = df.copy()
    num = (df["c"] - df["o"]).rolling(smooth, min_periods=smooth).mean()
    den = (df["h"] - df["l"]).rolling(smooth, min_periods=smooth).mean()
    df["rvi_num"] = num
    df["rvi_den"] = den
    df["rvi"] = num / den.replace(0, np.nan)
    df["rvi_signal"] = df["rvi"].rolling(
        signal_n, min_periods=signal_n
    ).apply(_wma, raw=True)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
