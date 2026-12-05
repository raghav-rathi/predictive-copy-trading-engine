"""Price Momentum Oscillator indicators (Carl Swenlin, DecisionPoint).

    roc     = 100 * (close / close[1] - 1)
    smooth1 = customEMA(roc, 35)
    PMO     = customEMA(10 * smooth1, 20)
    signal  = EMA(PMO, 10)          (standard span EMA)

The custom EMA uses the smoothing constant 2 / period (NOT
2 / (period + 1)) and is seeded from its first input value:
out[0] = x[0], out[i] = alpha * x[i] + (1 - alpha) * out[i-1].
The signal line is a standard EMA from strategies.base
(alpha = 2 / (span + 1), adjust=False).

Columns:

    roc         -- 1-bar rate of change in percent
    pmo_smooth1 -- custom-EMA(roc, 35)
    pmo         -- Price Momentum Oscillator
    pmo_signal  -- standard EMA(PMO, 10)

No lookahead: every value on bar i uses closes through bar i
only. roc is NaN on bar 0; PMO is valid from bar 1 and the
signal line from bar 10.
"""

import numpy as np
import pandas as pd

from strategies import base as B

ROC_FAST = 35
PMO_SLOW = 20
PMO_SIGNAL = 10


def custom_ema(s: pd.Series, period: int) -> pd.Series:
    """Swenlin custom EMA: alpha = 2 / period, seeded from the
    first non-NaN input value. NaN inputs are skipped (the
    previous value carries); leading NaNs stay NaN."""
    alpha = 2.0 / period
    vals = s.to_numpy(dtype=float)
    out = np.full(len(vals), np.nan)
    prev = None
    for i, v in enumerate(vals):
        if np.isnan(v):
            continue
        prev = float(v) if prev is None else alpha * float(v) + (1.0 - alpha) * prev
        out[i] = prev
    return pd.Series(out, index=s.index)


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    roc = 100.0 * (c / c.shift(1) - 1.0)
    smooth1 = custom_ema(roc, ROC_FAST)
    pmo = custom_ema(10.0 * smooth1, PMO_SLOW)
    df["roc"] = roc
    df["pmo_smooth1"] = smooth1
    df["pmo"] = pmo
    df["pmo_signal"] = B.ema(pmo, PMO_SIGNAL)
    return df
