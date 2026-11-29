"""Volume Price Trend (VPT) signals.

Entries and exits are the same VPT/signal-line cross events:

    long_entry  -- VPT crosses above its EMA(9) signal line
    long_exit   -- VPT crosses below its EMA(9) signal line
    short_entry -- VPT crosses below its EMA(9) signal line
    short_exit  -- VPT crosses above its EMA(9) signal line

The harness executes a signal on bar i at bar i+1's open, so
a cross detected at bar i's close is entered at the next
bar's open. Crosses are single-bar events (base.crossed_
above/below), so there is no re-fire while VPT stays on one
side of the signal line.

Variants (calibration only; shipped config is the defaults):
    signal_n -- length of the VPT signal EMA (shipped 9)
    use_zero_line -- instead of crossing the signal EMA,
                     trade VPT crossing the zero line
                     (long when VPT crosses above 0, short
                     when it crosses below 0). Diagnostic
                     only; the shipped config crosses the
                     signal line.

Signal columns are boolean, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

from strategies import base as B


def add_signals(
    df: pd.DataFrame,
    signal_n: int = 9,
    use_zero_line: bool = False,
) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    if use_zero_line:
        ref = pd.Series(np.zeros(n), index=df.index)
    else:
        # Recompute the signal EMA here so a calibration sweep over
        # signal_n only needs add_signals(df, signal_n=...); with the
        # default 9 this equals the df["vpt_signal"] column.
        ref = B.ema(df["vpt"], signal_n)
    up = B.crossed_above(df["vpt"], ref).fillna(False).to_numpy(bool)
    dn = B.crossed_below(df["vpt"], ref).fillna(False).to_numpy(bool)

    df["long_entry"] = up
    df["short_entry"] = dn
    df["long_exit"] = dn
    df["short_exit"] = up
    return df
