"""Bullish piercing line signals: long-only, no
confirmation bar.

Steve Nison, Japanese Candlestick Charting Techniques
(1991); Thomas Bulkowski, Encyclopedia of Candlestick
Charts. The pattern is identified on bar i, using the
prior bar i-1 and the current bar i:

    prior bar (i-1): long red body --
        close < open,
        body = open - close >= 0.5 x range,
        range = high - low >= 0.5 x ATR(14)
        (ATR(14) through the prior bar's close);
    current bar (i): gaps down and reclaims --
        open < low of the prior bar,
        close > midpoint of the prior bar's body
            ((open + close) / 2 of bar i-1),
        close > open (current bar is green).

    long_entry  = pattern on bar i
    short_entry = never (long-only; flat otherwise)
    long_exit   = never (exits are the 1.5xATR stop and
                  the 24-bar time exit in risk.py)
    short_exit  = never

The signal fires on bar i and executes at bar i+1's
open, per the house convention. No lookahead: the
prior-bar tests use bar i-1 only, the current-bar
tests use bar i's own open/close only, and ATR(14)
uses bars through i-1.

Boundary choices (fixed from the brief, not tuned):
a prior bar whose body is exactly half its range
counts (>= 0.5x); a current open exactly at the prior
low does not gap down (strict <); a current close
exactly at the prior body midpoint does not pierce
(strict >).
"""

import pandas as pd

BODY_FRAC = 0.5
RANGE_ATR_FRAC = 0.5


def add_signals(
    df: pd.DataFrame,
    body_frac: float = BODY_FRAC,
    range_atr_frac: float = RANGE_ATR_FRAC,
) -> pd.DataFrame:
    df = df.copy()
    o, h, l, c = df["o"], df["h"], df["l"], df["c"]
    atr = df["atr14"]

    o_prev = o.shift(1)
    h_prev = h.shift(1)
    l_prev = l.shift(1)
    c_prev = c.shift(1)
    atr_prev = atr.shift(1)

    range_prev = h_prev - l_prev
    body_prev = o_prev - c_prev
    midpoint_prev = (o_prev + c_prev) / 2

    long_red = (
        (c_prev < o_prev)
        & (body_prev >= body_frac * range_prev)
        & (range_prev >= range_atr_frac * atr_prev)
    )
    gap_down_reclaim = (
        (o < l_prev)
        & (c > midpoint_prev)
        & (c > o)
    )

    long_entry = (long_red & gap_down_reclaim).fillna(False)

    df["long_entry"] = long_entry.astype(bool)
    df["short_entry"] = pd.Series(False, index=df.index, dtype=bool)
    df["long_exit"] = pd.Series(False, index=df.index, dtype=bool)
    df["short_exit"] = pd.Series(False, index=df.index, dtype=bool)
    return df
