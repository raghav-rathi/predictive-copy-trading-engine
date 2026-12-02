"""Williams %R indicators (Larry Williams, 1973).

%R(14) = -100 * (highest high 14 - close) / (highest high 14 -
lowest low 14). The oscillator ranges from -100 (close at the
period low) to 0 (close at the period high); readings above -20
are overbought, below -80 oversold.

Columns:
    williams_r -- %R(14), range -100..0
    atr        -- Wilder ATR(14) for the risk layer

Flat-range bars (highest high == lowest low over the window)
make %R undefined: it is NaN, and no signal fires on those bars.
No lookahead: every value on bar i uses data through bar i's close.
"""

import numpy as np
import pandas as pd

from strategies import base as B

R_N = 14


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    hh = df["h"].rolling(R_N, min_periods=R_N).max()
    ll = df["l"].rolling(R_N, min_periods=R_N).min()
    rng = hh - ll
    df["williams_r"] = -100 * (hh - df["c"]) / rng.replace(0, np.nan)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
