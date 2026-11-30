"""Walk-forward hour-of-day seasonality signals.

Entries fire on the bar BEFORE the target hour so the harness
(executes at the next bar's open) enters exactly at the target
hour's open. The hour of bar i+1 is known from bar i's own
timestamp (hour_next), and rank membership of hour_next is
evaluated with trailing means through bar i -- no lookahead.

    long_entry  -- hour_next is in the top-6 ranked hours AND
                   the current hour is NOT in the top-6
                   (enter for the coming run of strong hours).
    long_exit   -- hour_next is NOT in the top-6 AND the current
                   hour IS in the top-6 (the strong run is over).
    short_entry -- mirror with the bottom-6 (weak hours).
    short_exit  -- mirror with the bottom-6.

A position therefore lasts exactly the run of top-6 (long) or
bottom-6 (short) hours. Top-6 = rank <= 6, bottom-6 =
rank >= 19, ranks recomputed each bar from the trailing
30-day hour means (see indicators.py).

The house 2xATR stop / 3xATR trail sit behind the signal
exits, with a 24-bar max hold.

Signal columns are boolean, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

from strategies.intraday_seasonality.indicators import _rank_matrix

TOP_K = 6


def add_signals(df: pd.DataFrame, top_k: int = TOP_K) -> pd.DataFrame:
    df = df.copy()
    ranks = _rank_matrix(df)
    idx = np.arange(len(df))
    hour = df["hour"].to_numpy(dtype=int)
    hour_next = df["hour_next"].to_numpy(dtype=int)
    rank_cur = ranks[idx, hour]
    rank_next = ranks[idx, hour_next]
    # NaN ranks compare False, so no signal fires before the
    # trailing means are valid.
    in_top_next = rank_next <= top_k
    in_top_cur = rank_cur <= top_k
    in_bot_next = rank_next >= 24 - top_k + 1
    in_bot_cur = rank_cur >= 24 - top_k + 1

    df["long_entry"] = pd.Series(in_top_next & ~in_top_cur, index=df.index).astype(bool)
    df["short_entry"] = pd.Series(in_bot_next & ~in_bot_cur, index=df.index).astype(bool)
    df["long_exit"] = pd.Series(~in_top_next & in_top_cur, index=df.index).astype(bool)
    df["short_exit"] = pd.Series(~in_bot_next & in_bot_cur, index=df.index).astype(bool)
    return df
