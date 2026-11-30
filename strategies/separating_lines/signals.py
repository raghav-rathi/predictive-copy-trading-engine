"""Separating lines signals.

    long_entry  -- bullish separating line completes on
                   bar i (2-candle sequence, see
                   indicators.py).
    short_entry -- bearish separating line completes on
                   bar i.
    long_exit   -- close crosses below SMA(20) (the
                   uptrend the pattern was continuing is
                   over).
    short_exit  -- close crosses above SMA(20).

The harness executes a signal on bar i at bar i+1's
open, so the entry is taken at the open after the
separating candle closes.

Signal columns are boolean, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    sma = df["sma20"]

    df["long_entry"] = df["separating_bull"].fillna(False).astype(bool)
    df["short_entry"] = df["separating_bear"].fillna(False).astype(bool)
    df["long_exit"] = crossed_below(c, sma).fillna(False).astype(bool)
    df["short_exit"] = crossed_above(c, sma).fillna(False).astype(bool)
    return df
