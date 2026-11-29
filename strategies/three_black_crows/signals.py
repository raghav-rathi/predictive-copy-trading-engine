"""Three Black Crows signals (short only).

The harness executes a signal on bar i at bar i+1's open,
so short_entry fires on the bar the third crow closes
(the 3rd crow's close); the short is entered at the next
bar's open.

    short_entry -- three_black_crows at bar i (strict:
                   three long-bodied down candles, closes
                   strictly descending, each of bars i-1
                   and i opening within the prior candle's
                   body). With require_open_within_body
                   False, the relaxed variant (no opens-
                   within-body rule) is used instead --
                   diagnostic only, see CALIBRATION.md.
    short_exit  -- first subsequent bar with a bullish
                   close (C > O). The harness only consults
                   this while a short is open, so a bullish
                   bar while flat is a no-op.
    long_entry / long_exit -- always False (short only).

Signal columns are boolean, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd


def add_signals(
    df: pd.DataFrame,
    require_open_within_body: bool = True,
) -> pd.DataFrame:
    df = df.copy()
    n = len(df)

    pattern = (
        df["three_black_crows"]
        if require_open_within_body
        else df["three_black_crows_relaxed"]
    )
    short_entry = pattern.fillna(False).to_numpy(bool)
    short_exit = (df["c"] > df["o"]).to_numpy(bool)

    df["long_entry"] = np.zeros(n, dtype=bool)
    df["short_entry"] = short_entry
    df["long_exit"] = np.zeros(n, dtype=bool)
    df["short_exit"] = short_exit
    return df
