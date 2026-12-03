"""Keltner Channel breakout signals.

Long entry:  close crosses above the upper band (close > kc_upper
              on bar i, <= on bar i-1).
Short entry: close crosses below the lower band.
Long exit:   close back at or below the centerline (close <= kc_mid)
             — price has come back inside the channel.
Short exit:  close back at or above the centerline (close >= kc_mid).

Entries are edge-based (one entry per breakout bar); exits are
level-based so a trade that re-enters the channel at any point
closes. A close exactly on a band never enters (strict > / <).

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    upper = df["kc_upper"]
    lower = df["kc_lower"]
    mid = df["kc_mid"]

    df["long_entry"] = crossed_above(c, upper).fillna(False).astype(bool)
    df["short_entry"] = crossed_below(c, lower).fillna(False).astype(bool)
    df["long_exit"] = (c <= mid).fillna(False).astype(bool)
    df["short_exit"] = (c >= mid).fillna(False).astype(bool)
    return df
