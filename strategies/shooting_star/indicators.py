"""Shooting star / inverted hammer indicators.

Thomas Bulkowski, Encyclopedia of Candlestick Charts;
Steve Nison, Japanese Candlestick Charting Techniques
(1991). Per-bar columns:

    ema50   -- EMA(50) of close (trend context: rally vs
               decline)
    atr14   -- Wilder ATR(14) (body-size floor)

No lookahead: EMA(50) and ATR(14) use closes / true
ranges through bar i only.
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
    return df
