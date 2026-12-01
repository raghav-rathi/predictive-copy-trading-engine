"""Daily-anchored VWAP reclaim indicators.

VWAP (volume-weighted average price) anchored at each UTC
day start is the standard institutional fair-value
benchmark: the cumulative typical-price x volume divided
by cumulative volume since 00:00 UTC. Per-bar columns:

    vwap_day      -- anchored VWAP (base.anchored_vwap)
    atr14         -- Wilder ATR(14) (stop/target sizing and
                     the slope-tolerance unit)
    vwap_slope12  -- vwap_day minus vwap_day 12 bars ago
                     (the flat-to-rising / flat-to-falling
                     filter, in price units)
    vwap_slope_tol -- slope tolerance, 0.1 x ATR(14)

No lookahead: VWAP uses typical prices and volumes
through bar i only (the anchor resets at 00:00 UTC,
never mid-day), ATR(14) is Wilder smoothing over true
ranges through bar i, and the 12-bar slope compares
bar i's VWAP with bar i-12's VWAP.
"""

import pandas as pd

from strategies import base as B

ATR_N = 14
SLOPE_BARS = 12
SLOPE_TOL_ATR = 0.1


def add_indicators(
    df: pd.DataFrame,
    atr_n: int = ATR_N,
    slope_bars: int = SLOPE_BARS,
    slope_tol_atr: float = SLOPE_TOL_ATR,
) -> pd.DataFrame:
    df = df.copy()
    df["vwap_day"] = B.anchored_vwap(df["h"], df["l"], df["c"], df["v"], df["t"])
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    df["vwap_slope12"] = df["vwap_day"] - df["vwap_day"].shift(slope_bars)
    df["vwap_slope_tol"] = slope_tol_atr * df["atr14"]
    return df
