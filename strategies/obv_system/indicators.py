"""On-Balance Volume trend system indicators.

    obv      -- cumulative signed volume: +v when the close rises,
                -v when it falls, 0 on an unchanged close
                (Joseph Granville's OBV)
    obv_prev -- OBV one bar ago (for the direction test)
    obv_dir  -- +1 when OBV rose on bar i, -1 when it fell, 0 flat
    sma20    -- SMA(20) of close, the price trend line
    atr      -- Wilder ATR(14) for the risk layer

No lookahead: OBV on bar i uses closes/volumes through bar i
only. obv is 0 on the first bar (no prior close); sma20 is
NaN until 20 bars.
"""

import numpy as np
import pandas as pd

from strategies import base as B

SMA_N = 20


def add_indicators(df: pd.DataFrame, sma_n: int = SMA_N) -> pd.DataFrame:
    df = df.copy()
    direction = np.sign(df["c"].diff().fillna(0.0))
    df["obv"] = (direction * df["v"]).cumsum()
    df["obv_prev"] = df["obv"].shift(1)
    df["obv_dir"] = np.sign(df["obv"] - df["obv_prev"]).fillna(0).astype(int)
    df["sma20"] = B.sma(df["c"], sma_n)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
