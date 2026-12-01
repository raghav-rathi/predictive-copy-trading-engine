"""Double top indicators.

Thomas Bulkowski, Encyclopedia of Chart Patterns;
Investopedia, "Double Top". Per-bar columns:

    atr14   -- Wilder ATR(14) (trough-depth test)

No lookahead: ATR(14) uses true ranges through bar i
only. The swing-high detector lives in signals.py and
is lagged 5 bars by construction (see its docstring).
"""

import pandas as pd

from strategies import base as B

ATR_N = 14


def add_indicators(
    df: pd.DataFrame, atr_n: int = ATR_N
) -> pd.DataFrame:
    df = df.copy()
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
