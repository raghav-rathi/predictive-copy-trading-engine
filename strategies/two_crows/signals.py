"""Upside-Gap Two Crows signals: bearish reversal, short only.

Steve Nison, Japanese Candlestick Charting Techniques (1991),
ch. 6. The pattern completes on bar i over candles i-2, i-1, i:

    c1 (i-2): WHITE body >= 0.6 x ATR(14)
    c2 (i-1): BLACK, open > c1 close (the "gap"), close below
              its open but still above c1's close (holds
              above c1's close)
    c3 (i):   BLACK, open inside c2's body (between c2's close
              and c2's open), close < c2 close AND close <=
              c1 close (closes back into / through c1)
    filter:   close above SMA(20) (uptrend)

    short_entry = pattern completes on bar i
    short_exit  = close crosses above SMA(20)
    long_entry / long_exit = all False (short only)

Crypto adaptation (see CALIBRATION.md): in Nison's
equities context the "gap" is a price gap between
sessions. Crypto trades 24/7, so there is no session gap;
the gap is read as c2 opening above c1's close
(open > prior close), the same-session analogue. The
body-size test uses the ATR at bar i.

Signal columns are boolean, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above

BODY_MULT = 0.6


def add_signals(df: pd.DataFrame, body_mult: float = BODY_MULT) -> pd.DataFrame:
    df = df.copy()
    o, c = df["o"], df["c"]
    atr = df["atr14"]
    sma = df["sma20"]

    o1, c1 = o.shift(2), c.shift(2)
    o2, c2 = o.shift(1), c.shift(1)
    o3, c3 = o, c

    c1_white = c1 > o1
    c1_body = (c1 - o1) >= body_mult * atr
    c2_black = c2 < o2
    c2_gap = o2 > c1
    c2_holds = c2 > c1
    c3_black = c3 < o3
    c3_open_inside = (o3 > c2) & (o3 < o2)
    c3_close = (c3 < c2) & (c3 <= c1)
    uptrend = c > sma

    pattern = (
        c1_white
        & c1_body
        & c2_black
        & c2_gap
        & c2_holds
        & c3_black
        & c3_open_inside
        & c3_close
        & uptrend
    ).fillna(False)
    short_entry = pattern.astype(bool)

    short_exit = crossed_above(c, sma).fillna(False)

    df["long_entry"] = pd.Series(False, index=df.index)
    df["short_entry"] = short_entry
    df["long_exit"] = pd.Series(False, index=df.index)
    df["short_exit"] = short_exit.astype(bool)
    return df
