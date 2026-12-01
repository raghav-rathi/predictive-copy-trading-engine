"""Double Bottom indicators.

Bulkowski, Encyclopedia of Chart Patterns (2nd ed.); the
double bottom is the classic W-pattern bullish reversal.
Per-bar columns:

    atr14 -- Wilder ATR(14) (rebound-peak test, sizing)

No lookahead: ATR(14) is Wilder smoothing over true
ranges through bar i.
"""

import pandas as pd

from strategies import base as B

ATR_N = 14


def add_indicators(df: pd.DataFrame, atr_n: int = ATR_N) -> pd.DataFrame:
    df = df.copy()
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
