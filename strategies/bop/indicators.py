"""Balance of Power (BOP) indicators — Igor Livshin.

Raw BOP per bar measures where the close sits inside the bar's
range, i.e. who won the bar, buyers or sellers:

    raw_bop = (close - open) / (high - low)

+1 means the bar closed at its high after opening at its low
(buyers fully in control); -1 the mirror image; 0 a doji or a
zero-range bar. A zero-range bar (high == low) is guarded to
raw_bop = 0 instead of dividing by zero.

The shipped signal line is the EMA(14) of raw BOP, which damps
the per-bar noise while keeping the zero line as the control
flip: smoothed BOP above zero means buyers have held control
over the recent window, below zero means sellers have.

Per-bar columns:

    raw_bop -- (c - o) / (h - l), 0 on zero-range bars
    bop     -- EMA(14) of raw_bop (NaN for the first 13 bars)
    atr14   -- Wilder ATR(14) for risk

No lookahead: raw BOP uses only the bar's own OHLC; the EMA
uses only bars up to and including the current one.
"""

import numpy as np
import pandas as pd

from strategies import base as B

BOP_N = 14
ATR_N = 14


def add_indicators(df: pd.DataFrame, bop_n: int = BOP_N, atr_n: int = ATR_N) -> pd.DataFrame:
    df = df.copy()
    rng = df["h"] - df["l"]
    df["raw_bop"] = np.where(rng == 0, 0.0, (df["c"] - df["o"]) / rng.replace(0, np.nan))
    df["bop"] = B.ema(df["raw_bop"], bop_n)
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
