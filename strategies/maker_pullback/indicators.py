"""Maker-pullback indicators.

Pullback-to-VWAP limit-entry strategy on 1h bars, designed around
maker execution from the start. Per-bar columns:

    ema50    -- EMA(50) of close (trend filter)
    atr14    -- Wilder ATR(14) (target/stop scale)
    vwap_day -- session VWAP: typical price x volume, reset daily
                at 00:00 UTC (``strategies.base.anchored_vwap``)

No lookahead: EMA(50), ATR(14) and the session VWAP use data
through bar i only (the VWAP cumulates within the UTC day, so
bar i's VWAP is known at bar i's close).
"""

import pandas as pd

from strategies import base as B

EMA_N = 50
ATR_N = 14


def add_indicators(
    df: pd.DataFrame, ema_n: int = EMA_N, atr_n: int = ATR_N
) -> pd.DataFrame:
    df = df.copy()
    df["ema50"] = B.ema(df["c"], ema_n)
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    df["vwap_day"] = B.anchored_vwap(df["h"], df["l"], df["c"], df["v"], df["t"])
    return df
