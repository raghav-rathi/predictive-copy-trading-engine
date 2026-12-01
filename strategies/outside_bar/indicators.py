"""Outside Bar indicators.

Al Brooks, Reading Price Charts Bar by Bar; Larry
Williams outside-bar concept. Per-bar columns:

    atr14    -- Wilder ATR(14) (harness stop sizing)
    ema50    -- EMA(50) of close (trend filter)
    med_range20 -- median true bar range (high - low) of
                 the prior 20 bars (outside-bar size test)

No lookahead: EMA(50) and ATR(14) use closes through bar
i; med_range20 is the median of bars i-20..i-1, shifted so
the outside bar itself never enters its own size test.
"""

import pandas as pd

from strategies import base as B

ATR_N = 14
EMA_N = 50
MED_N = 20


def add_indicators(
    df: pd.DataFrame, atr_n: int = ATR_N, ema_n: int = EMA_N, med_n: int = MED_N
) -> pd.DataFrame:
    df = df.copy()
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    df["ema50"] = B.ema(df["c"], ema_n)
    df["med_range20"] = (df["h"] - df["l"]).rolling(med_n, min_periods=med_n).median().shift(1)
    return df
