"""ADXR signals.

Wilder ADXR trend system, fixed before any backtest:

    long_entry  -- +DI crosses above -DI AND ADXR is rising
                   on that bar (the trend is strengthening).
    short_entry -- -DI crosses above +DI AND ADXR is rising.
    long_exit   -- -DI crosses above +DI (no ADXR gate on
                   exits: get out when direction flips).
    short_exit  -- +DI crosses above -DI.

The ADXR gate is the whole point of this strategy versus
the plain DI-cross strategies (adx_di_cross,
adx_dmi_trend, adx_trend_system): a DI cross that fires
while ADXR is flat or falling is a stalling trend, not a
new one, and is skipped. The harness executes a signal on
bar i at bar i+1's open, so entries and exits are always
one bar behind the cross that generated them.

Variant (calibration only; shipped config is the default):
    adxr_gate=False -- DI crosses enter regardless of ADXR
                       direction. Diagnostic only; the
                       shipped config keeps the gate on.

Signal columns are boolean, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

from strategies import base as B


def add_signals(df: pd.DataFrame, adxr_gate: bool = True) -> pd.DataFrame:
    df = df.copy()
    plus = df["plus_di"]
    minus = df["minus_di"]
    cross_up = B.crossed_above(plus, minus)
    cross_dn = B.crossed_above(minus, plus)
    rising = df["adxr_rising"].fillna(False)

    if adxr_gate:
        long_entry = cross_up & rising
        short_entry = cross_dn & rising
    else:
        long_entry = cross_up
        short_entry = cross_dn
    long_exit = cross_dn
    short_exit = cross_up

    df["long_entry"] = np.asarray(long_entry, dtype=bool)
    df["short_entry"] = np.asarray(short_entry, dtype=bool)
    df["long_exit"] = np.asarray(long_exit, dtype=bool)
    df["short_exit"] = np.asarray(short_exit, dtype=bool)
    return df
