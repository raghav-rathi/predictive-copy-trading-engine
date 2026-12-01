"""Engulfing indicators.

Thomas Bulkowski, Encyclopedia of Candlestick Charts;
StockCharts candlestick dictionary (Engulfing Pattern).
Per-bar columns:

    ema50       -- EMA(50) of close (trend filter)
    atr14       -- Wilder ATR(14) (sizing via the harness)
    vol_avg20   -- SMA(20) of volume through the PRIOR bar
                   (volume filter benchmark)

No lookahead: EMA(50) and ATR(14) use closes through bar
i; vol_avg20 is shifted by one bar so the engulfing
bar's own volume never inflates its own benchmark.
"""

import pandas as pd

from strategies import base as B

EMA_N = 50
ATR_N = 14
VOL_N = 20


def add_indicators(
    df: pd.DataFrame, ema_n: int = EMA_N, atr_n: int = ATR_N, vol_n: int = VOL_N
) -> pd.DataFrame:
    df = df.copy()
    df["ema50"] = B.ema(df["c"], ema_n)
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    df["vol_avg20"] = B.sma(df["v"], vol_n).shift(1)
    return df
