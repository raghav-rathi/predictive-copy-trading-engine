"""Breakaway pattern signals.

    long_entry  -- bullish breakaway completes on bar i
                   (5-candle sequence, see indicators.py).
    short_entry -- bearish breakaway completes on bar i.
    long_exit   -- close crosses above SMA(20) (the
                   downtrend that the bullish breakaway
                   reversed is over).
    short_exit  -- close crosses below SMA(20).

The harness executes a signal on bar i at bar i+1's
open, so the entry is taken at the open after the
reversal candle closes.

Signal columns are boolean, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    sma = df["sma20"]

    df["long_entry"] = df["breakaway_bull"].fillna(False).astype(bool)
    df["short_entry"] = df["breakaway_bear"].fillna(False).astype(bool)
    df["long_exit"] = crossed_above(c, sma).fillna(False).astype(bool)
    df["short_exit"] = crossed_below(c, sma).fillna(False).astype(bool)
    return df
