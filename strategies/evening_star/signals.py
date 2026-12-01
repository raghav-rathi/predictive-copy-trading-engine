"""Evening Star signals: bearish 3-candle reversal, short only.

Bulkowski (thepatternsite.com) / StockCharts candlestick
dictionary. The exact mirror of the Morning Star. The
pattern completes on bar i over candles i-2, i-1, i:

    c1 (i-2): LONG GREEN body >= 0.5 x ATR(14)
    c2 (i-1): SMALL body (< 0.5 x ATR(14)), opening above
              c1's close (a gap is NOT required -- 24/7
              crypto rarely gaps)
    c3 (i):   LONG RED, closing at least past the
              midpoint of c1's body
    filter:   prior uptrend -- close above EMA(50)

    short_entry = pattern completes on bar i
    short_exit  = close crosses above the star's high
                  (c2's high, frozen at pattern completion
                  and carried forward until exit or a new
                  pattern resets it) -- the reversal is
                  invalidated
    long_entry / long_exit = all False (short only)

Crypto adaptation (see CALIBRATION.md): the textbook
pattern wants c2 to gap above c1. Crypto trades 24/7,
so gaps are rare and the brief drops the gap
requirement, keeping only "c2 opens above c1's close".
The body-size tests use the ATR at bar i.

Resistance column: `evening_star_resistance` is set to
the c2 high on pattern bars and forward-filled; it is
NaN before the first pattern. short_exit uses
crossed_above against that frozen level, and is blocked
on a pattern bar itself and on any bar where the
resistance level was just (re)set, so an entry and an
exit can never fire on the same bar.

Signal columns are boolean, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

from strategies.base import crossed_above

BODY_MULT = 0.5


def add_signals(df: pd.DataFrame, body_mult: float = BODY_MULT) -> pd.DataFrame:
    df = df.copy()
    o, c = df["o"], df["c"]
    atr = df["atr14"]
    ema = df["ema50"]

    o1, c1 = o.shift(2), c.shift(2)
    o2, c2 = o.shift(1), c.shift(1)
    h2 = df["h"].shift(1)
    o3, c3 = o, c

    c1_green = c1 > o1
    c1_body = (c1 - o1) >= body_mult * atr
    mid1 = (o1 + c1) / 2.0
    c2_small = (c2 - o2).abs() < body_mult * atr
    c2_above = o2 > c1
    c3_red = c3 < o3
    c3_past_mid = c3 <= mid1
    uptrend = c > ema

    pattern = (
        c1_green
        & c1_body
        & c2_small
        & c2_above
        & c3_red
        & c3_past_mid
        & uptrend
    ).fillna(False)
    short_entry = pattern.astype(bool)

    # Star high: c2's high frozen at pattern completion,
    # carried forward until a new pattern resets it.
    resistance = pd.Series(
        np.where(pattern, h2, np.nan), index=df.index
    ).ffill()
    df["evening_star_resistance"] = resistance

    short_exit = (
        crossed_above(c, resistance)
        & ~short_entry
        & (resistance == resistance.shift(1))
    ).fillna(False)

    df["long_entry"] = pd.Series(False, index=df.index)
    df["short_entry"] = short_entry
    df["long_exit"] = pd.Series(False, index=df.index)
    df["short_exit"] = short_exit.astype(bool)
    return df
