"""Vortex Indicator with rising-line confirmation (Botes & Siepman).

Canonical construction (Technical Analysis of Stocks & Commodities,
Jan 2010):

    VM+ = |h - l.shift(1)|, VM- = |l - h.shift(1)|
    TR  = base.true_range(h, l, c)
    VI+ = rolling 14-sum of VM+ / rolling 14-sum of TR
    VI- = rolling 14-sum of VM- / rolling 14-sum of TR

Columns:
    vi_plus  -- VI+(14)
    vi_minus -- VI-(14)
    atr      -- Wilder ATR(14) for the risk layer

The first bar has no prior low/high, so VM+/VM- are 0 there; VI is
NaN for the first 13 bars and first valid on bar 14 (index 13).

No lookahead: every rolling sum on bar i uses data through bar i only.
"""

import numpy as np
import pandas as pd

from strategies import base as B

VORTEX_N = 14


def vortex(h: pd.Series, l: pd.Series, c: pd.Series,
           n: int = VORTEX_N) -> pd.DataFrame:
    """Return vi_plus / vi_minus for the Vortex Indicator with window n."""
    vm_pos = (h - l.shift(1)).abs().fillna(0.0)
    vm_neg = (l - h.shift(1)).abs().fillna(0.0)
    tr = B.true_range(h, l, c)
    sum_pos = vm_pos.rolling(n, min_periods=n).sum()
    sum_neg = vm_neg.rolling(n, min_periods=n).sum()
    sum_tr = tr.rolling(n, min_periods=n).sum()
    safe = sum_tr.replace(0.0, np.nan)
    vi_pos = sum_pos / safe
    vi_neg = sum_neg / safe
    return pd.DataFrame({"vi_plus": vi_pos, "vi_minus": vi_neg})


def add_indicators(df: pd.DataFrame, n: int = VORTEX_N) -> pd.DataFrame:
    df = df.copy()
    v = vortex(df["h"], df["l"], df["c"], n)
    df["vi_plus"] = v["vi_plus"]
    df["vi_minus"] = v["vi_minus"]
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
