"""True Strength Index indicators (William Blau, 1991).

    m    = close - close[1]
    TSI  = 100 * EMA(EMA(m, 25), 13) / EMA(EMA(|m|, 25), 13)
    sig  = EMA(TSI, 7)

All EMAs are the standard span EMAs from strategies.base
(alpha = 2 / (span + 1), adjust=False). A zero denominator
(a flat stretch: |m| smooths to exactly 0) yields TSI = 0
rather than a division error; NaN before the double smoothing
warms up stays NaN.

Columns:

    tsi        -- True Strength Index, -100..100
    tsi_signal -- EMA(7) of TSI

No lookahead: every value on bar i uses closes through bar i
only. The first valid TSI row is bar 37 (25 + 13 - 1) and the
first valid signal row is bar 43.
"""

import numpy as np
import pandas as pd

from strategies import base as B

TSI_FAST = 25
TSI_SLOW = 13
TSI_SIGNAL = 7


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    m = c.diff()
    num = B.ema(B.ema(m, TSI_FAST), TSI_SLOW)
    den = B.ema(B.ema(m.abs(), TSI_FAST), TSI_SLOW)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = 100.0 * num / den
    # Denominator exactly 0 (flat series) -> TSI 0; NaN denominators
    # (warmup) stay NaN because NaN != 0 is True and ratio is NaN.
    tsi = ratio.where(den != 0, 0.0)
    df["tsi"] = tsi
    df["tsi_signal"] = B.ema(tsi, TSI_SIGNAL)
    return df
