"""Ease of Movement (Richard Arms) indicators.

Classic Arms Ease of Movement per bar:

    mid[i]      = (H[i] + L[i]) / 2
    distance[i] = mid[i] - mid[i-1]
    box_ratio   = v[i] / (H[i] - L[i])
    EOM_raw[i]  = distance[i] / box_ratio
                = distance[i] * (H[i] - L[i]) / v[i]

Guards (spec): a zero-range bar (H == L) or a zero-volume
bar (v == 0) gives EOM_raw = 0, not a division-by-zero or
an infinite value. The first bar has no previous midpoint,
so EOM_raw is NaN there.

Smoothed EOM = EMA(14) of EOM_raw (pandas ewm, adjust=False,
min_periods=14, so the smoothed series is NaN until 14
valid raw values exist). Plus Wilder ATR(14) for risk.

No lookahead: every column is a pure function of bars up to
and including the current bar's close.
"""

import numpy as np
import pandas as pd

from strategies import base as B

EMA_N = 14
ATR_N = 14


def add_indicators(df: pd.DataFrame, ema_n: int = EMA_N, atr_n: int = ATR_N) -> pd.DataFrame:
    df = df.copy()
    mid = (df["h"] + df["l"]) / 2
    distance = mid.diff()
    bar_range = df["h"] - df["l"]
    v = df["v"]
    # distance * range / volume; guards force 0 on zero-range
    # and zero-volume bars instead of inf/NaN.
    raw = distance * bar_range / v.replace(0, np.nan)
    raw = raw.where((bar_range != 0) & (v != 0), 0.0)
    df["eom_raw"] = raw
    df["eom"] = B.ema(raw, ema_n)
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
