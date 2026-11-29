"""Percentage Volume Oscillator (PVO) indicators.

Classic volume oscillator (Investopedia):

    PVO = (EMA12(volume) - EMA26(volume)) / EMA26(volume) * 100

    signal = EMA(9) of PVO  (standard PVO signal line)

Per-bar columns:

    ema12_vol  -- EMA(12) of volume
    ema26_vol  -- EMA(26) of volume
    pvo        -- Percentage Volume Oscillator, in percent
    pvo_signal -- EMA(9) of PVO
    atr14      -- Wilder ATR(14) for risk

No lookahead: all EMAs are causal (adjust=False, min_periods=n).
Guard: where EMA26(volume) == 0, PVO is set to 0 (no division
by zero). PVO is NaN for the first 25 bars (EMA26 warmup).

Signal-line note: PVO is NaN for its first 25 bars, and a
naive ``ema(pvo, 9)`` would stay NaN forever -- pandas'
adjust=False ewm propagates a NaN seed forward indefinitely.
The signal line is therefore computed as EMA(9) over the
PVO series from its first valid value onward (NaN prefix
dropped, result reindexed), which is the standard 9-period
EMA of PVO once PVO is defined. See CALIBRATION.md.
"""

import numpy as np
import pandas as pd

from strategies import base as B

FAST_N = 12
SLOW_N = 26
SIGNAL_N = 9
ATR_N = 14


def _ema_from_first_valid(s: pd.Series, n: int) -> pd.Series:
    """EMA(n) of ``s`` computed from its first valid value onward.

    ``base.ema`` (adjust=False) propagates a leading NaN forward
    forever, so a series with a NaN prefix (like PVO, undefined
    until EMA26 warms up) would come back all-NaN. Dropping the
    NaN prefix and reindexing gives the standard EMA once the
    series is defined.
    """
    out = pd.Series(np.nan, index=s.index, dtype=float)
    valid = s.dropna()
    if len(valid) == 0:
        return out
    out.loc[valid.index] = B.ema(valid, n).to_numpy()
    return out


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    e12 = B.ema(df["v"], FAST_N)
    e26 = B.ema(df["v"], SLOW_N)
    pvo = (e12 - e26) / e26.replace(0, np.nan) * 100.0
    # Guard: EMA26 == 0 -> PVO = 0 (no division by zero). NaN
    # stays NaN where EMA26 is still warming up.
    pvo = pvo.where(e26 != 0, 0.0)
    df["ema12_vol"] = e12
    df["ema26_vol"] = e26
    df["pvo"] = pvo
    df["pvo_signal"] = _ema_from_first_valid(pvo, SIGNAL_N)
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], ATR_N)
    return df
