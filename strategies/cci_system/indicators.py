"""Donald Lambert CCI(20) breakout (thrust) indicators.

The Commodity Channel Index measures how far the typical price
has strayed from its own moving average, in units of mean
deviation:

    tp   = (h + l + c) / 3
    sma  = SMA(tp, 20)
    md   = mean(|tp - sma|) over the same 20 bars (the current
           window's mean applied to every bar in the window,
           the canonical TA-Lib definition)
    cci  = (tp - sma) / (0.015 * md)

The 0.015 constant scales CCI so that ~70-80% of readings fall
inside +/-100 in Lambert's original design. This strategy trades
the BREAKOUT reading: a push through +100 is momentum thrust
to the upside, a push through -100 thrust to the downside.

This is deliberately different from cci_zero_cross (zero-line
cross + SMA(50) filter) and cci_extreme (return through +/-100,
exit at zero): here the crossing OF the +/-100 level itself is
the entry, and falling back inside the level is the exit.

Columns:

    cci -- CCI(20), 0 when the 20-bar mean deviation is zero,
           NaN until 20 bars
    atr -- Wilder ATR(14) for the risk layer

No lookahead: all windows are trailing (min_periods=n). A zero
mean deviation (a dead-flat window) maps to CCI = 0, the neutral
midpoint, instead of dividing by zero.
"""

import numpy as np
import pandas as pd

from strategies import base as B

CCI_N = 20          # shipped default (fixed a priori, Lambert's standard)
UPPER = 100         # long breakout level
LOWER = -100        # short breakout level
SCALE = 0.015       # Lambert's scaling constant


def _mean_dev(window: np.ndarray) -> float:
    return float(np.mean(np.abs(window - window.mean())))


def add_indicators(df: pd.DataFrame, cci_n: int = CCI_N) -> pd.DataFrame:
    df = df.copy()
    tp = (df["h"] + df["l"] + df["c"]) / 3.0
    sma = tp.rolling(cci_n, min_periods=cci_n).mean()
    md = tp.rolling(cci_n, min_periods=cci_n).apply(_mean_dev, raw=True)
    cci = (tp - sma) / (SCALE * md)
    cci = cci.where(md != 0, 0.0)
    df["cci"] = cci
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
