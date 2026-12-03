"""Moving Average Ribbon indicators.

Eight EMAs (10, 15, 20, 25, 30, 35, 40, 45), adjust=False,
min_periods=n, as in strategies/base.py ema. In an uptrend the
ribbon fans out with the fastest EMA on top; in a downtrend
it inverts with the fastest at the bottom; in a range the
lines tangle and cross each other.

Columns:

    ema_<span> -- the eight EMAs, named by span
    rib_1..rib_8 -- the same eight EMAs in fastest-to-slowest
        order (the canonical columns signals.py reads, so
        alternate span sets can be swept without renaming)
    atr -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i
only. The slowest EMA(45) is NaN until 45 bars.
"""

import pandas as pd

from strategies import base as B

SPANS = (10, 15, 20, 25, 30, 35, 40, 45)


def add_indicators(df: pd.DataFrame, spans=SPANS) -> pd.DataFrame:
    df = df.copy()
    for k, span in enumerate(spans, start=1):
        col = B.ema(df["c"], span)
        df[f"ema_{span}"] = col
        df[f"rib_{k}"] = col
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
