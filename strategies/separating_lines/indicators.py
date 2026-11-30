"""Separating lines indicators.

Steve Nison, Japanese Candlestick Charting Techniques
(1991), ch. 7, "Separating Lines", p. 147: a 2-candle
continuation pattern. In an uptrend, a black candle is
followed by a white candle that opens at (separates
from) the SAME open as the black candle and then closes
above that open -- the two lines separate from a common
starting point, and the trend continues. The bearish
version mirrors it in a downtrend.

Per-bar columns (plus Wilder ATR(14) and SMA(20) for
the trend filter):

    body       -- C - O (positive on a white candle)
    body_abs   -- |C - O|
    atr14      -- Wilder ATR(14), for the body-size and
                  open-tolerance rules
    sma20      -- SMA(20) of close, the trend filter
    separating_bull -- the bullish 2-candle sequence
                       completes on this bar
    separating_bear -- the bearish mirror completes here

Bullish, completing on bar i (candles i-1, i):

    c1 (i-1): BLACK body >= 0.3 x ATR(14)
    c2 (i):   WHITE, |c2 open - c1 open| <= 0.1 x ATR(14),
              close > c1 open
    trend:    close above SMA(20)

Bearish is the exact mirror: white c1, black c2 with the
same open, close below c1's open, close below SMA(20).

ADAPTATION (see CALIBRATION.md): Nison's pattern needs
the two candles to open at exactly the same price. On
1h crypto that essentially never happens -- the open is
the previous close, so an exact repeat open would need
a zero-move bar in between. The shipped rule therefore
allows |c2 open - c1 open| <= 0.1 x ATR(14): the opens
are the same within a tenth of an ATR, i.e. the two
lines still separate from (practically) the same point.
This is a tolerance, not a different pattern, and the
0.1 x ATR value was fixed before any backtest.

IMPLEMENTATION CHOICE (documented, not tuned): all
body-vs-ATR thresholds are evaluated against the ATR
at the completing bar i (see breakaway_pattern for the
same convention). No lookahead: every value at bar i
uses only bars <= i.
"""

import pandas as pd

from strategies import base as B

ATR_N = 14
SMA_N = 20
C1_BODY_ATR = 0.3   # c1 body must be at least 0.3 x ATR(14)
OPEN_TOL_ATR = 0.1  # the two opens must agree within 0.1 x ATR(14)


def add_indicators(
    df: pd.DataFrame,
    atr_n: int = ATR_N,
    sma_n: int = SMA_N,
    c1_body_atr: float = C1_BODY_ATR,
    open_tol_atr: float = OPEN_TOL_ATR,
) -> pd.DataFrame:
    df = df.copy()
    o = df["o"]
    h = df["h"]
    l = df["l"]
    c = df["c"]

    df["atr14"] = B.atr(h, l, c, atr_n)
    df["sma20"] = B.sma(c, sma_n)
    body = c - o
    babs = body.abs()
    df["body"] = body
    df["body_abs"] = babs
    atr = df["atr14"]
    sma = df["sma20"]

    # The two candles: c1 = bar i-1, c2 = bar i.
    o1, o2 = o.shift(1), o
    c1, c2 = c.shift(1), c
    b1, b2 = body.shift(1), body
    a1 = babs.shift(1)

    same_open = (o2 - o1).abs() <= open_tol_atr * atr

    # ---- Bullish: black candle, then a white candle from
    # (practically) the same open, closing above that open.
    bull = (
        (b1 < 0) & (a1 >= c1_body_atr * atr)
        & (b2 > 0) & same_open & (c2 > o1)
        & (c > sma)
    ).fillna(False)

    # ---- Bearish: mirror image.
    bear = (
        (b1 > 0) & (a1 >= c1_body_atr * atr)
        & (b2 < 0) & same_open & (c2 < o1)
        & (c < sma)
    ).fillna(False)

    df["separating_bull"] = bull.astype(bool)
    df["separating_bear"] = bear.astype(bool)
    return df
