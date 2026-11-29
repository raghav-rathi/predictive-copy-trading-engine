"""ADXR indicators.

Wilder's Average Directional Movement Rating (ADXR), from
J. Welles Wilder, "New Concepts in Technical Trading Systems"
(1978): ADXR is the average of ADX now and ADX 14 bars ago.

Per-bar columns (all Wilder smoothing, no lookahead):

    adx         -- Wilder ADX(14)
    plus_di     -- Wilder +DI(14)
    minus_di    -- Wilder -DI(14)
    adxr        -- (ADX[i] + ADX[i-14]) / 2; first valid at bar 28
                  (ADX needs 14 bars, the 14-bar lag needs 14 more)
    adxr_rising -- ADXR[i] > ADXR[i-1]
    atr14       -- Wilder ATR(14) for risk

ADXR rising means the trend is strengthening in Wilder's
sense: the average of current and lagged trend strength is
climbing. A flat or falling ADXR means the trend is
stalling even if a DI cross just fired.
"""

import pandas as pd

from strategies import base as B

ADX_N = 14
ADXR_LAG = 14
ATR_N = 14


def add_indicators(
    df: pd.DataFrame,
    adx_n: int = ADX_N,
    adxr_lag: int = ADXR_LAG,
    atr_n: int = ATR_N,
) -> pd.DataFrame:
    df = df.copy()
    dmi = B.adx(df["h"], df["l"], df["c"], adx_n)
    df["adx"] = dmi["adx"]
    df["plus_di"] = dmi["plus_di"]
    df["minus_di"] = dmi["minus_di"]
    df["adxr"] = (df["adx"] + df["adx"].shift(adxr_lag)) / 2
    df["adxr_rising"] = df["adxr"] > df["adxr"].shift(1)
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
