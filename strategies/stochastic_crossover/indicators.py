"""Slow Stochastic Oscillator indicators (George Lane).

Fast %K(14) = 100 * (close - lowest low 14) / (highest high 14 -
lowest low 14). Slow %K = SMA(3) of fast %K. %D = SMA(3) of
slow %K. The slow %K / %D pair is the textbook "slow stochastic"
used by Lane and StockCharts.

Columns:
    stoch_k -- slow %K (SMA(3) of fast %K(14)), 0..100
    stoch_d -- %D (SMA(3) of slow %K), 0..100
    atr     -- Wilder ATR(14) for the risk layer

Flat-range bars (highest high == lowest low over the window) make
fast %K undefined: it is NaN, and no signal fires on those bars.
No lookahead: every value on bar i uses data through bar i's close.
"""

import numpy as np
import pandas as pd

from strategies import base as B

K_N = 14
SMOOTH_N = 3


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    hh = df["h"].rolling(K_N, min_periods=K_N).max()
    ll = df["l"].rolling(K_N, min_periods=K_N).min()
    rng = hh - ll
    fast_k = 100 * (df["c"] - ll) / rng.replace(0, np.nan)
    slow_k = B.sma(fast_k, SMOOTH_N)
    df["stoch_k"] = slow_k
    df["stoch_d"] = B.sma(slow_k, SMOOTH_N)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
