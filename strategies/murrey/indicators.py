"""Murrey Math octave-grid indicators.

T.H. Murrey (1995), Gann eighths: price moves inside an octave
divided into 8 equal steps. The frame here is the trailing
64-bar range -- H64 = highest high, L64 = lowest low -- split
into 8ths:

    step   = (H64 - L64) / 8
    0/8    = L64            (octave bottom, support)
    4/8    = (H64 + L64)/2 (the magnet / balance line)
    8/8    = H64            (octave top, resistance)
    -2/8   = L64 - 2*step   (extreme overshoot below)
    +2/8   = H64 + 2*step   (extreme overshoot above)

Per-bar columns (plus Wilder ATR(14) for risk):

    murrey_h64, murrey_l64, murrey_step
    murrey_0_8, murrey_4_8, murrey_8_8
    murrey_m2_8, murrey_p2_8
    atr14

SPEC CORRECTION (see CALIBRATION.md): the brief defined the
frame as bars i-63..i, i.e. including the current bar. With
that window a close can NEVER be below 0/8 or above 8/8 --
L64[i] <= l[i] <= c[i] <= h[i] <= H64[i] by construction --
so the rejection entries in signals.py could never fire.
The frame is therefore lagged one bar: the level at bar i
is the trailing 64-bar range over bars i-64..i-1 (the frame
as it stood before the current bar's close). This is the
closest faithful reading: the octave is the recent range,
and the current close is judged against it. Levels are
first valid at bar 64. No lookahead: every level at bar i
uses only bars through i-1, and ATR is Wilder smoothing.

Simplification (documented, not tuned): no rounding of the
octave to a standard Murrey frame -- the raw 64-bar range
is the frame, per the brief.
"""

import pandas as pd

from strategies import base as B

LOOKBACK = 64
ATR_N = 14


def add_indicators(
    df: pd.DataFrame, lookback: int = LOOKBACK, atr_n: int = ATR_N
) -> pd.DataFrame:
    df = df.copy()
    # Trailing 64-bar frame, lagged one bar (see module docstring):
    # at bar i the frame covers bars i-64..i-1.
    h64 = df["h"].rolling(lookback, min_periods=lookback).max().shift(1)
    l64 = df["l"].rolling(lookback, min_periods=lookback).min().shift(1)
    step = (h64 - l64) / 8.0
    df["murrey_h64"] = h64
    df["murrey_l64"] = l64
    df["murrey_step"] = step
    df["murrey_0_8"] = l64
    df["murrey_4_8"] = (h64 + l64) / 2
    df["murrey_8_8"] = h64
    df["murrey_m2_8"] = l64 - 2 * step
    df["murrey_p2_8"] = h64 + 2 * step
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
