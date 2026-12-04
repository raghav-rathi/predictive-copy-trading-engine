"""Williams Accumulation/Distribution (WAD) indicators.

Larry Williams' WAD (TA-Lib ``wad``). It is a PRICE-ONLY
indicator: no volume enters the calculation anywhere, which
is the point of the exercise — WAD asks how much of each
bar's range the close managed to keep, and accumulates it.

Per bar (prev_c = prior bar's close):
    TRH = max(prev_c, high)
    TRL = min(prev_c, low)
    if close > prev_c:  increment = close - TRL
    if close < prev_c:  increment = close - TRH
    if close == prev_c: increment = 0
    WAD = cumulative sum of increments (first bar: 0, no prior close)

The trading signal is the oscillator form: WAD minus its
13-bar SMA. In a steady trend WAD runs ahead of its own
average (oscillator > 0 in an uptrend, < 0 in a downtrend);
the oscillator crossing zero marks the turn.

Columns:

    trh, trl -- true range high/low per bar
    wad_inc  -- per-bar WAD increment
    wad      -- cumulative WAD
    wad_sma  -- SMA(WAD, 13)
    wad_osc  -- wad - wad_sma (the oscillator)
    ema_20   -- EMA(close, 20) trend filter
    atr      -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses data through bar i
only. wad_sma is NaN until 13 bars; ema_20 until 20 bars.
"""

import numpy as np
import pandas as pd

from strategies import base as B

SMA_N = 13
EMA_N = 20


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    prev_c = df["c"].shift(1)
    trh = pd.concat([prev_c, df["h"]], axis=1).max(axis=1)
    trl = pd.concat([prev_c, df["l"]], axis=1).min(axis=1)
    df["trh"] = trh
    df["trl"] = trl
    inc = np.where(
        df["c"] > prev_c,
        df["c"] - trl,
        np.where(df["c"] < prev_c, df["c"] - trh, 0.0),
    )
    df["wad_inc"] = pd.Series(np.nan_to_num(inc, nan=0.0), index=df.index)
    df["wad"] = df["wad_inc"].cumsum()
    df["wad_sma"] = B.sma(df["wad"], SMA_N)
    df["wad_osc"] = df["wad"] - df["wad_sma"]
    df["ema_20"] = B.ema(df["c"], EMA_N)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
