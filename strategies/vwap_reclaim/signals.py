"""VWAP reclaim signals: two-sided, trend-following.

Standard VWAP prop-trading concept: VWAP is the
institutional fair-value benchmark for the day. A
reclaim -- price spending time on one side of VWAP and
then closing back through it -- is read as the day's
value area accepting the other side.

    long_entry  = close crosses back ABOVE VWAP after the
                  close has been below VWAP for >= 6 bars,
                  while VWAP is flat-to-rising over the
                  last 12 bars (slope >= -0.1 x ATR)
    short_entry = close crosses back BELOW VWAP after the
                  close has been above VWAP for >= 6 bars,
                  while VWAP is flat-to-falling over the
                  last 12 bars (slope <= +0.1 x ATR)
    long_exit   = opposite reclaim (the short-entry
                  condition) -- a short reclaim closes a
                  long, and vice versa
    short_exit  = opposite reclaim (the long-entry
                  condition)

The 6-bar run is measured on bars i-6..i-1, all strictly
on the far side of VWAP; the crossing bar i itself is
the reclaim. The slope test compares VWAP at bar i with
VWAP at bar i-12; the 0.1 x ATR tolerance is what
"flat-to-" means -- a VWAP drifting down by less than a
tenth of an ATR over 12 bars still counts as flat for a
long (and symmetrically for a short). See
CALIBRATION.md: the result is sensitive to this
tolerance, which is a property of the filter, not a
tuning invitation -- the shipped 0.1 is the brief's
value.

Signal columns are boolean, no NaN, no lookahead: every
input (close, VWAP, ATR, the 6-bar run, the 12-bar
slope) uses only bars through i.
"""

import numpy as np
import pandas as pd

from strategies.base import crossed_above, crossed_below

BELOW_BARS = 6
SLOPE_BARS = 12
SLOPE_TOL_ATR = 0.1


def add_signals(
    df: pd.DataFrame,
    below_bars: int = BELOW_BARS,
    slope_bars: int = SLOPE_BARS,
    slope_tol_atr: float = SLOPE_TOL_ATR,
) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    vwap = df["vwap_day"]
    atr = df["atr14"]

    slope = vwap - vwap.shift(slope_bars)
    tol = slope_tol_atr * atr

    below = c < vwap
    above = c > vwap
    # All `below_bars` bars before i on the far side of VWAP.
    below_run = (
        below.shift(1).rolling(below_bars, min_periods=below_bars).min() == 1.0
    )
    above_run = (
        above.shift(1).rolling(below_bars, min_periods=below_bars).min() == 1.0
    )

    long_entry = (
        crossed_above(c, vwap) & below_run & (slope >= -tol)
    ).fillna(False)
    short_entry = (
        crossed_below(c, vwap) & above_run & (slope <= tol)
    ).fillna(False)

    df["long_entry"] = long_entry.astype(bool)
    df["short_entry"] = short_entry.astype(bool)
    # Exit on the opposite reclaim.
    df["long_exit"] = short_entry.astype(bool)
    df["short_exit"] = long_entry.astype(bool)
    return df
