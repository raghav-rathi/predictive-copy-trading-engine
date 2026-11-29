"""Volume Price Trend (VPT) indicators — Joseph Granville.

VPT is a cumulative volume-weighted trend indicator: each bar
adds volume scaled by that bar's percentage price change, so
the indicator rises when price rises on heavy volume and falls
when price falls on heavy volume.

    VPT[0] = 0
    VPT[i] = VPT[i-1] + v[i] * (c[i] - c[i-1]) / c[i-1]

Computed as the cumsum of the per-bar term, with the first
term 0 (no prior close). The signal line is EMA(9) of VPT;
plus Wilder ATR(14) for risk.

No lookahead: every term uses only the current and previous
bar's close and the current bar's volume; the EMA is a
causal exponential smoothing.
"""

import numpy as np
import pandas as pd

from strategies import base as B

SIGNAL_N = 9
ATR_N = 14


def compute_vpt(c: pd.Series, v: pd.Series) -> pd.Series:
    """Cumulative Volume Price Trend. First bar contributes 0."""
    pct = c.pct_change().fillna(0.0)
    term = v * pct
    return term.cumsum()


def add_indicators(df: pd.DataFrame, signal_n: int = SIGNAL_N,
                   atr_n: int = ATR_N) -> pd.DataFrame:
    df = df.copy()
    df["vpt"] = compute_vpt(df["c"], df["v"])
    df["vpt_signal"] = B.ema(df["vpt"], signal_n)
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
