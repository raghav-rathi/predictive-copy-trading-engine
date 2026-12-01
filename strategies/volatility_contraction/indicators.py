"""Volatility Contraction Pattern indicators.

Mark Minervini, Trade Like a Stock Market Wizard
(McGraw-Hill, 2013): the VCP is a base of 2-6
successive pullbacks off a rising 50-day average, each
shallower than the prior, resolving in a breakout
above the base high on rising volume.

Per-bar columns:

    ema50    -- EMA(50) of close (trend context: the
                base forms above a RISING 50 EMA)
    atr14    -- Wilder ATR(14) (contraction test: ATR
                must shrink from one pullback to the
                next)
    vol_ma20 -- SMA(20) of volume (breakout test:
                volume > 1.3x its 20-bar average)

No lookahead: every window uses bars through i only.
"""

import pandas as pd

from strategies import base as B

EMA_N = 50
ATR_N = 14
VOL_N = 20


def add_indicators(
    df: pd.DataFrame,
    ema_n: int = EMA_N,
    atr_n: int = ATR_N,
    vol_n: int = VOL_N,
) -> pd.DataFrame:
    df = df.copy()
    df["ema50"] = B.ema(df["c"], ema_n)
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    df["vol_ma20"] = df["v"].rolling(vol_n, min_periods=vol_n).mean()
    return df
