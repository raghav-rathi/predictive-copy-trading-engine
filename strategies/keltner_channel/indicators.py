"""Keltner Channel breakout indicators.

    kc_mid   -- EMA(20) of close (the channel centerline)
    kc_upper -- kc_mid + 2.0 * ATR(10)
    kc_lower -- kc_mid - 2.0 * ATR(10)
    atr      -- Wilder ATR(14) for the risk layer

Uses strategies/base.py keltner (ema with adjust=False,
min_periods=n; Wilder ATR). The 2.0 multiplier is the
textbook Keltner width (Raschke's popularized setting);
base.keltner defaults to 1.5, so k is passed explicitly.

No lookahead: every value on bar i uses data through bar i
only. kc_mid is NaN until 20 bars, ATR(10) until 10 bars.
"""

import pandas as pd

from strategies import base as B

EMA_N = 20
ATR_N = 10
MULT = 2.0


def add_indicators(df: pd.DataFrame, ema_n: int = EMA_N,
                   atr_n: int = ATR_N, mult: float = MULT) -> pd.DataFrame:
    df = df.copy()
    kc = B.keltner(df["h"], df["l"], df["c"], ema_n=ema_n,
                   atr_n=atr_n, k=mult)
    df["kc_mid"] = kc["kc_mid"]
    df["kc_upper"] = kc["kc_upper"]
    df["kc_lower"] = kc["kc_lower"]
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
