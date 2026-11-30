"""Breakaway pattern indicators.

Steve Nison, Japanese Candlestick Charting Techniques
(1991), ch. 8, "Breakaway": a 5-candle reversal pattern.
The bullish version reverses a decline; the bearish
version mirrors it.

Per-bar columns (plus Wilder ATR(14) and SMA(20) for the
trend filter):

    body       -- C - O (positive on a white candle)
    body_abs   -- |C - O|
    atr14      -- Wilder ATR(14), for the body-size rules
    sma20      -- SMA(20) of close, the trend filter
    breakaway_bull -- the bullish 5-candle sequence
                      completes on this bar
    breakaway_bear -- the bearish mirror completes here

Bullish, completing on bar i (candles i-4..i):

    c1 (i-4): BLACK body >= 0.8 x ATR(14)
    c2 (i-3): BLACK, open < c1 close, close < c1 close
    c3 (i-2): BLACK, close < c2 close,
              body <= 0.5 x c1 body (small, slowing)
    c4 (i-1): BLACK, close < c3 close,
              body <= 0.5 x c1 body
    c5 (i):   WHITE body >= 0.6 x ATR(14),
              close > c2 close (closes back into the
              gap zone)
    trend:    close below SMA(20)

Bearish is the exact mirror (white c1..c4 rising, black
c5, close above SMA(20)).

ADAPTATION (see CALIBRATION.md): Nison's original
pattern is defined on daily bars with real gaps -- c2
"gaps down" below c1's close. On 24/7 1h crypto there
are no session gaps; a gap is read as the open printing
below the prior close (c2 open < c1 close), which on
continuous trading is the same price action: the market
opened the new bar below where the last one closed.
Nothing else in the pattern is changed.

IMPLEMENTATION CHOICE (documented, not tuned): all
body-vs-ATR thresholds are evaluated against the ATR
at the completing bar i. ATR(14) moves slowly, so this
is a negligible simplification versus per-candle ATR,
and it keeps the rule a pure function of the 5-candle
window plus atr14[i]. No lookahead: every value at bar
i uses only bars <= i.
"""

import pandas as pd

from strategies import base as B

ATR_N = 14
SMA_N = 20
C1_BODY_ATR = 0.8   # c1 body must be at least 0.8 x ATR(14)
C5_BODY_ATR = 0.6   # c5 body must be at least 0.6 x ATR(14)
SMALL_BODY_FRAC = 0.5  # c3/c4 bodies at most half of c1's body


def add_indicators(
    df: pd.DataFrame,
    atr_n: int = ATR_N,
    sma_n: int = SMA_N,
    c1_body_atr: float = C1_BODY_ATR,
    c5_body_atr: float = C5_BODY_ATR,
    small_body_frac: float = SMALL_BODY_FRAC,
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

    # Shifted views of the five candles (c1 = i-4 ... c5 = i).
    b1, b2, b3, b4, b5 = (body.shift(k) for k in (4, 3, 2, 1, 0))
    a1, a2, a3, a4, a5 = (babs.shift(k) for k in (4, 3, 2, 1, 0))
    o1, o2, o3, o4, o5 = (o.shift(k) for k in (4, 3, 2, 1, 0))
    c1, c2, c3, c4, c5 = (c.shift(k) for k in (4, 3, 2, 1, 0))

    # ---- Bullish: four black candles grinding down, then a
    # strong white candle that closes back above c2's close.
    bull = (
        (b1 < 0) & (a1 >= c1_body_atr * atr)
        & (b2 < 0) & (o2 < c1) & (c2 < c1)
        & (b3 < 0) & (c3 < c2) & (a3 <= small_body_frac * a1)
        & (b4 < 0) & (c4 < c3) & (a4 <= small_body_frac * a1)
        & (b5 > 0) & (a5 >= c5_body_atr * atr) & (c5 > c2)
        & (c < sma)
    ).fillna(False)

    # ---- Bearish: mirror image.
    bear = (
        (b1 > 0) & (a1 >= c1_body_atr * atr)
        & (b2 > 0) & (o2 > c1) & (c2 > c1)
        & (b3 > 0) & (c3 > c2) & (a3 <= small_body_frac * a1)
        & (b4 > 0) & (c4 > c3) & (a4 <= small_body_frac * a1)
        & (b5 < 0) & (a5 >= c5_body_atr * atr) & (c5 < c2)
        & (c > sma)
    ).fillna(False)

    df["breakaway_bull"] = bull.astype(bool)
    df["breakaway_bear"] = bear.astype(bool)
    return df
