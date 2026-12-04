"""Wilder Swing Index + Accumulative Swing Index (ASI) indicators.

J. Welles Wilder, "New Concepts in Technical Trading Systems"
(1978). Per bar i (Cy, Oy = prior bar close/open):

    A = |H - Cy|   B = |L - Cy|   C = |H - L|   D = |Cy - Oy|
    R = A - 0.5*B + 0.25*D   if A >= max(B, C)
        B - 0.5*A + 0.25*D   if B >= C
        C + 0.25*D           otherwise
    K = max(A, B)
    SI = 50 * [(C - Cy) + 0.5*(C - O) + 0.25*(Cy - Oy)] / R * K / T
    ASI = cumulative sum of SI

T is Wilder's "limit move": the maximum price change allowed in
one period on the exchange the future trades on. Crypto has no
exchange limit move, so T is set to 3 x ATR(14), rolling per
coin -- a documented, explicit choice, not a Wilder constant.
T only scales SI (and hence ASI); it does not change the sign
of SI or the timing of ASI swing breaks.

Columns:

    si          -- Swing Index (NaN on bar 0, no prior close;
                   0 on a perfectly flat bar where R == 0)
    asi         -- Accumulative Swing Index (starts at 0)
    t_limit     -- 3 x ATR(14)
    atr         -- Wilder ATR(14) for the risk layer
    ema_20      -- EMA(20) of close
    asi_high_20 -- max ASI over the prior 20 bars (excl. current)
    asi_low_20  -- min ASI over the prior 20 bars (excl. current)

No lookahead: every value on bar i uses OHLC through bar i only.
"""

import numpy as np
import pandas as pd

from strategies import base as B

SWING_N = 20
EMA_N = 20
ATR_N = 14
T_MULT = 3.0


def swing_index_values(o, h, l, c, t_limit):
    """Vectorized SI given a T series. Pure function, unit-testable.

    ``t_limit`` must be a Series aligned with o/h/l/c. Bars where
    R == 0 (flat bar, identical OHLC to the prior close) get SI 0;
    bar 0 (no prior close) is NaN.
    """
    cy = c.shift(1)
    oy = o.shift(1)
    a = (h - cy).abs()
    b = (l - cy).abs()
    cc = (h - l).abs()
    d = (cy - oy).abs()
    r = np.where(
        a >= np.maximum(b, cc),
        a - 0.5 * b + 0.25 * d,
        np.where(b >= cc, b - 0.5 * a + 0.25 * d, cc + 0.25 * d),
    )
    k = np.maximum(a, b)
    num = (c - cy) + 0.5 * (c - o) + 0.25 * (cy - oy)
    t = t_limit.to_numpy(dtype=float) if hasattr(t_limit, "to_numpy") else np.asarray(t_limit, dtype=float)
    r = np.asarray(r, dtype=float)
    k = np.asarray(k, dtype=float)
    num = np.asarray(num, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        si = 50.0 * num / r * k / t
    si = np.where((r > 0) & np.isfinite(t) & (t > 0), si, 0.0)
    # Bar 0 has no prior close: keep NaN there.
    si = pd.Series(si, index=c.index)
    si.iloc[0] = np.nan
    return si


def add_indicators(df: pd.DataFrame, swing_n=SWING_N, ema_n=EMA_N,
                   atr_n=ATR_N, t_mult=T_MULT) -> pd.DataFrame:
    df = df.copy()
    df["atr"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    df["t_limit"] = t_mult * df["atr"]
    df["si"] = swing_index_values(df["o"], df["h"], df["l"], df["c"], df["t_limit"])
    df["asi"] = df["si"].fillna(0.0).cumsum()
    df["ema_20"] = B.ema(df["c"], ema_n)
    df["asi_high_20"] = df["asi"].rolling(swing_n, min_periods=swing_n).max().shift(1)
    df["asi_low_20"] = df["asi"].rolling(swing_n, min_periods=swing_n).min().shift(1)
    return df
