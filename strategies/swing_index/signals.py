"""Wilder Swing Index signals.

Long entry:  ASI breaks above its prior 20-bar swing high
             (crossed_above) AND close above EMA(20).
Short entry: ASI breaks below its prior 20-bar swing low
             (crossed_below) AND close below EMA(20).
Long exit:   ASI breaks below its prior 20-bar swing low.
Short exit:  ASI breaks above its prior 20-bar swing high.

Entries are edge-based: the breakout bar is the only bar on
which ASI exceeds the max of the prior 20 bars while the
previous bar did not, so one entry per breakout. Exits use
the opposite swing extreme -- a full ASI swing reversal.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    asi = df["asi"]
    hi = df["asi_high_20"]
    lo = df["asi_low_20"]
    c = df["c"]
    ema20 = df["ema_20"]

    df["long_entry"] = (crossed_above(asi, hi) & (c > ema20)).fillna(False).astype(bool)
    df["short_entry"] = (crossed_below(asi, lo) & (c < ema20)).fillna(False).astype(bool)
    df["long_exit"] = crossed_below(asi, lo).fillna(False).astype(bool)
    df["short_exit"] = crossed_above(asi, hi).fillna(False).astype(bool)
    return df
