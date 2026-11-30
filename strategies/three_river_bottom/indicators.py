"""Three River Bottom indicators (Steve Nison, 1991).

Bullish reversal pattern, "Three Mountains and Three Rivers",
Japanese Candlestick Charting Techniques (1991), ch. 6. The
long-only mirror of Three Black Crows. The pattern completes
on bar i over candles i-2, i-1, i:

    c1 (i-2): BLACK body >= 0.5 x ATR(14), lower shadow >=
              1.0 x body. A long black candle with a long
              lower shadow -- the first river.
    c2 (i-1): HAMMER -- body <= 0.35 x range, lower shadow
              >= 2 x body, low < c1 low. The second river,
              probing below c1's low.
    c3 (i):   WHITE body >= 0.3 x ATR(14), close > c2 close.
              The third river, confirming the turn.

Trend filter: the pattern must form in a decline -- c1's
close below SMA(20) at c1's own bar (see signals.py /
CALIBRATION.md for why the filter is judged at c1, not at
the completion bar).

The ATR thresholds for c1 and c3 are judged against ATR(14)
at the completion bar i (the only ATR the pattern's close
can see). No gap requirement: crypto trades 24/7, so the
classic "gap down" between the rivers is not required --
documented as a deviation in CALIBRATION.md.

Per-bar columns:

    sma20, atr14
    river_c1, river_c2, river_c3   -- per-leg flags
    in_decline                     -- c1 close < SMA(20) at i-2
    three_river_bottom             -- all three legs (pattern
                                      only; the trend filter is
                                      applied in signals.py)

No lookahead: every flag at bar i uses only bars <= i.
"""

import numpy as np
import pandas as pd

from strategies import base as B

ATR_N = 14
SMA_N = 20
C1_BODY_ATR = 0.5    # c1 body >= 0.5 x ATR
C1_SHADOW_BODY = 1.0  # c1 lower shadow >= 1.0 x body
C2_BODY_RANGE = 0.35  # hammer body <= 0.35 x range
C2_SHADOW_BODY = 2.0  # hammer lower shadow >= 2 x body
C3_BODY_ATR = 0.3    # c3 body >= 0.3 x ATR


def add_indicators(
    df: pd.DataFrame, atr_n: int = ATR_N, sma_n: int = SMA_N
) -> pd.DataFrame:
    df = df.copy()
    o = df["o"]
    h = df["h"]
    l = df["l"]
    c = df["c"]

    sma = B.sma(c, sma_n)
    atr = B.atr(h, l, c, atr_n)
    df["sma20"] = sma
    df["atr14"] = atr

    rng = h - l
    body = (o - c).abs()
    lower_shadow = pd.concat([o, c], axis=1).min(axis=1) - l

    # --- c1 = bar i-2: long black candle, long lower shadow ---
    o1, c1, l1 = o.shift(2), c.shift(2), l.shift(2)
    body1 = o1 - c1  # positive on a black candle
    shadow1 = c1 - l1  # black candle: min(o, c) = c
    df["river_c1"] = (
        (c1 < o1)
        & (body1 >= C1_BODY_ATR * atr)
        & (shadow1 >= C1_SHADOW_BODY * body1)
    )

    # --- c2 = bar i-1: hammer, low below c1's low ---
    o2, h2, l2, c2 = o.shift(1), h.shift(1), l.shift(1), c.shift(1)
    rng2 = h2 - l2
    body2 = (o2 - c2).abs()
    shadow2 = pd.concat([o2, c2], axis=1).min(axis=1) - l2
    df["river_c2"] = (
        (rng2 > 0)
        & (body2 <= C2_BODY_RANGE * rng2)
        & (shadow2 >= C2_SHADOW_BODY * body2)
        & (l2 < l1)
    )

    # --- c3 = bar i: white candle, close above c2's close ---
    body3 = c - o
    df["river_c3"] = (
        (c > o)
        & (body3 >= C3_BODY_ATR * atr)
        & (c > c2)
    )

    # Trend filter judged at c1 (the decline the pattern
    # bottoms out of): c1's close below its own SMA(20).
    df["in_decline"] = (c1 < sma.shift(2)).fillna(False)

    df["three_river_bottom"] = (
        df["river_c1"] & df["river_c2"] & df["river_c3"]
    )
    return df
