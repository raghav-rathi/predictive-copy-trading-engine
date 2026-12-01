"""Morning Star signals: bullish 3-candle reversal, long only.

Bulkowski (thepatternsite.com) / StockCharts candlestick
dictionary. The pattern completes on bar i over candles
i-2, i-1, i:

    c1 (i-2): LONG RED body >= 0.5 x ATR(14)
    c2 (i-1): SMALL body (< 0.5 x ATR(14)), opening below
              c1's close (a gap is NOT required -- 24/7
              crypto rarely gaps)
    c3 (i):   LONG GREEN, closing at least past the
              midpoint of c1's body
    filter:   prior downtrend -- close below EMA(50)

    long_entry = pattern completes on bar i
    long_exit  = close crosses below the star's low (c2's
                 low, frozen at pattern completion and
                 carried forward until exit or a new
                 pattern resets it) -- the reversal is
                 invalidated
    short_entry / short_exit = all False (long only)

Crypto adaptation (see CALIBRATION.md): the textbook
pattern wants c2 to gap below c1. Crypto trades 24/7,
so gaps are rare and the brief drops the gap
requirement, keeping only "c2 opens below c1's close".
The body-size tests use the ATR at bar i.

Support column: `morning_star_support` is set to the
c2 low on pattern bars and forward-filled; it is NaN
before the first pattern. long_exit uses crossed_below
against that frozen level, and is blocked on a pattern
bar itself and on any bar where the support level was
just (re)set, so an entry and an exit can never fire
on the same bar.

Signal columns are boolean, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

from strategies.base import crossed_below

BODY_MULT = 0.5


def add_signals(df: pd.DataFrame, body_mult: float = BODY_MULT) -> pd.DataFrame:
    df = df.copy()
    o, c = df["o"], df["c"]
    atr = df["atr14"]
    ema = df["ema50"]

    o1, c1 = o.shift(2), c.shift(2)
    o2, c2 = o.shift(1), c.shift(1)
    l2 = df["l"].shift(1)
    o3, c3 = o, c

    c1_red = c1 < o1
    c1_body = (o1 - c1) >= body_mult * atr
    mid1 = (o1 + c1) / 2.0
    c2_small = (c2 - o2).abs() < body_mult * atr
    c2_below = o2 < c1
    c3_green = c3 > o3
    c3_past_mid = c3 >= mid1
    downtrend = c < ema

    pattern = (
        c1_red
        & c1_body
        & c2_small
        & c2_below
        & c3_green
        & c3_past_mid
        & downtrend
    ).fillna(False)
    long_entry = pattern.astype(bool)

    # Star low: c2's low frozen at pattern completion,
    # carried forward until a new pattern resets it.
    support = pd.Series(np.where(pattern, l2, np.nan), index=df.index).ffill()
    df["morning_star_support"] = support

    long_exit = (
        crossed_below(c, support) & ~long_entry & (support == support.shift(1))
    ).fillna(False)

    df["long_entry"] = long_entry
    df["short_entry"] = pd.Series(False, index=df.index)
    df["long_exit"] = long_exit.astype(bool)
    df["short_exit"] = pd.Series(False, index=df.index)
    return df
