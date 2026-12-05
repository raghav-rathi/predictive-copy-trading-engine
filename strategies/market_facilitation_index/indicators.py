"""Bill Williams Market Facilitation Index indicators ("Trading Chaos").

MFI = (H - L) / V per bar (V = 0 -> MFI = 0). Each bar is
classified against the prior bar:

    Green = MFI up + volume up
    Fade  = MFI down + volume down
    Fake  = MFI up + volume down
    Squat = MFI down + volume up

A squat bar is Williams' absorption bar: range narrows while
volume rises, i.e. buyers and sellers fighting to a standstill
before the next move. squat_high / squat_low carry the most
recent squat bar's high / low forward (NaN until the first
squat prints) so the signal layer can test the breakout
resolution against them.

Columns:

    mfi        -- (H-L)/V, 0 when V = 0
    mfi_up     -- MFI above the prior bar's MFI
    vol_up     -- volume above the prior bar's volume
    is_green / is_fade / is_fake / is_squat -- classification
    squat_high -- high of the most recent squat bar (ffill)
    squat_low  -- low of the most recent squat bar (ffill)
    atr        -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses data through bar i only.
Bar 0 has no prior bar, so it is classified as none of the four
(no Fade on bar 0).
"""

import numpy as np
import pandas as pd

from strategies import base as B


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    h = df["h"].to_numpy(dtype=float)
    l = df["l"].to_numpy(dtype=float)
    v = df["v"].to_numpy(dtype=float)
    n = len(df)

    mfi = np.where(v > 0, (h - l) / np.where(v > 0, v, 1.0), 0.0)
    df["mfi"] = mfi

    mfi_prev = np.concatenate([[np.nan], mfi[:-1]])
    v_prev = np.concatenate([[np.nan], v[:-1]])
    mfi_up = (mfi > mfi_prev).astype(bool)
    vol_up = (v > v_prev).astype(bool)
    df["mfi_up"] = mfi_up
    df["vol_up"] = vol_up

    valid = np.zeros(n, dtype=bool)
    valid[1:] = True  # bar 0 has no prior bar to compare against
    df["is_green"] = (mfi_up & vol_up & valid).astype(bool)
    df["is_fade"] = ((~mfi_up) & (~vol_up) & valid).astype(bool)
    df["is_fake"] = (mfi_up & (~vol_up) & valid).astype(bool)
    df["is_squat"] = ((~mfi_up) & vol_up & valid).astype(bool)

    squat_high = pd.Series(np.where(df["is_squat"].to_numpy(), h, np.nan))
    squat_low = pd.Series(np.where(df["is_squat"].to_numpy(), l, np.nan))
    df["squat_high"] = squat_high.ffill().to_numpy()
    df["squat_low"] = squat_low.ffill().to_numpy()
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
