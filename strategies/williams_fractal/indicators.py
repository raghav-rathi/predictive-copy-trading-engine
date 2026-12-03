"""Williams Fractal breakout indicators.

A Bill Williams fractal is a 5-bar pattern: an up fractal has
its middle bar's high strictly above the highs of the two bars
on either side; a down fractal has its middle bar's low
strictly below the lows of the two bars on either side.

A fractal is only *known* once the two right-hand bars have
closed, so the fractal level is recorded at the confirmation
bar (center + 2), never at the center bar itself — no
lookahead. ``last_up_frac`` / ``last_down_frac`` carry the
most recent confirmed fractal level forward (ffill).

Columns:

    up_fractal   -- confirmed up-fractal high (NaN except on confirmation bars)
    down_fractal -- confirmed down-fractal low (NaN except on confirmation bars)
    last_up_frac   -- most recent confirmed up-fractal high, forward-filled
    last_down_frac -- most recent confirmed down-fractal low, forward-filled
    atr -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses OHLC through bar i
only. The first fractal can confirm at bar 4.
"""

import numpy as np
import pandas as pd

from strategies import base as B

HALF = 2  # bars on each side of the fractal center (5-bar pattern)


def _fractals(h: pd.Series, l: pd.Series, half: int = HALF):
    """Return (up_confirmed, down_confirmed) series.

    Up fractal centered at j: h[j] strictly greater than the
    highs of the ``half`` bars on each side. The level is
    placed at bar j + half (confirmation bar).
    """
    n = len(h)
    h_v = h.to_numpy(dtype=float)
    l_v = l.to_numpy(dtype=float)
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    for j in range(half, n - half):
        if all(h_v[j] > h_v[k] for k in range(j - half, j + half + 1) if k != j):
            up[j + half] = h_v[j]
        if all(l_v[j] < l_v[k] for k in range(j - half, j + half + 1) if k != j):
            dn[j + half] = l_v[j]
    return (
        pd.Series(up, index=h.index, name="up_fractal"),
        pd.Series(dn, index=h.index, name="down_fractal"),
    )


def add_indicators(df: pd.DataFrame, half: int = HALF) -> pd.DataFrame:
    df = df.copy()
    up, dn = _fractals(df["h"], df["l"], half=half)
    df["up_fractal"] = up
    df["down_fractal"] = dn
    df["last_up_frac"] = up.ffill()
    df["last_down_frac"] = dn.ffill()
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
