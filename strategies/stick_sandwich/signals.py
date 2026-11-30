"""Stick Sandwich signals: bullish reversal, long only.

Steve Nison, Japanese Candlestick Charting Techniques (1991).
The pattern completes on bar i over candles i-2, i-1, i:

    c1 (i-2): BLACK body >= 0.5 x ATR(14)
    c2 (i-1): WHITE, close above the midpoint of c1's body
    c3 (i):   BLACK, |c3 close - c1 close| <= 0.1 x ATR(14)
              (matching closes)
    filter:   close below SMA(20) (decline)

    long_entry = pattern completes on bar i
    long_exit  = close crosses below the matched-close support
                 level (the c1 close, frozen at pattern
                 completion and carried forward until exit or
                 a new pattern resets it)
    short_entry / short_exit = all False (long only)

Crypto adaptation (see CALIBRATION.md): textbook matching
closes are exactly equal. Exact equality never happens on
1h crypto, so "matching" is |c3 close - c1 close| <=
0.1 x ATR(14), measured against the ATR at bar i. The
body-size test likewise uses the ATR at bar i.

Support column: `stick_sandwich_support` is set to the c1
close on pattern bars and forward-filled; it is NaN before
the first pattern. long_exit uses crossed_below against
that frozen level, and is blocked on a pattern bar itself
and on any bar where the support level was just (re)set,
so an entry and an exit can never fire on the same bar.

Signal columns are boolean, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

from strategies.base import crossed_below

BODY_MULT = 0.5
MATCH_TOL = 0.1


def add_signals(
    df: pd.DataFrame, body_mult: float = BODY_MULT, match_tol: float = MATCH_TOL
) -> pd.DataFrame:
    df = df.copy()
    o, c = df["o"], df["c"]
    atr = df["atr14"]
    sma = df["sma20"]

    o1, c1 = o.shift(2), c.shift(2)
    o2, c2 = o.shift(1), c.shift(1)
    o3, c3 = o, c

    c1_black = c1 < o1
    c1_body = (o1 - c1) >= body_mult * atr
    mid1 = (o1 + c1) / 2.0
    c2_white = c2 > o2
    c2_above_mid = c2 > mid1
    c3_black = c3 < o3
    c3_matches = (c3 - c1).abs() <= match_tol * atr
    decline = c < sma

    pattern = (
        c1_black
        & c1_body
        & c2_white
        & c2_above_mid
        & c3_black
        & c3_matches
        & decline
    ).fillna(False)
    long_entry = pattern.astype(bool)

    # Matched-close support: c1 close frozen at pattern
    # completion, carried forward until a new pattern resets it.
    support = pd.Series(
        np.where(pattern, c1, np.nan), index=df.index
    ).ffill()
    df["stick_sandwich_support"] = support

    long_exit = (
        crossed_below(c, support)
        & ~long_entry
        & (support == support.shift(1))
    ).fillna(False)

    df["long_entry"] = long_entry
    df["short_entry"] = pd.Series(False, index=df.index)
    df["long_exit"] = long_exit.astype(bool)
    df["short_exit"] = pd.Series(False, index=df.index)
    return df
