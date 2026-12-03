"""Price Channel breakout signals.

Long entry:  close crosses above the 20-bar channel high.
Short entry: close crosses below the 20-bar channel low.
Long exit:   close crosses below the channel midpoint (the
             breakout has retraced halfway back into the range).
Short exit:  close crosses above the channel midpoint.

The midpoint exit is the documented choice: the opposite
channel edge would wait for a full round trip of the range,
while the midpoint banks the breakout early and cuts a failed
breakout before it gives everything back. The channel itself
is the prior 20 bars (see indicators.py), so a breakout bar's
own high/low never defines the level it breaks.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    ch = df["channel_high"]
    cl = df["channel_low"]
    mid = df["channel_mid"]

    df["long_entry"] = crossed_above(c, ch).fillna(False).astype(bool)
    df["short_entry"] = crossed_below(c, cl).fillna(False).astype(bool)
    df["long_exit"] = crossed_below(c, mid).fillna(False).astype(bool)
    df["short_exit"] = crossed_above(c, mid).fillna(False).astype(bool)
    return df
