"""Rolling VWAP bands signals.

Long entry:  close crosses above the upper band (VWAP + 1.5 sd).
Short entry: close crosses below the lower band (VWAP - 1.5 sd).
Long exit:   close crosses back below the VWAP line.
Short exit:  close crosses back above the VWAP line.

This is a breakout read of the bands, not a reversion read:
a close outside the band means price has stretched far enough
from the volume-weighted fair value that momentum, not
mean-reversion, is the bet — and the trade is held until
price comes all the way back to VWAP. The exit is therefore
wide by design; the harness stop/trail does the cutting when
the stretch keeps stretching.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    vwap = df["vwap"]
    upper = df["vwap_upper"]
    lower = df["vwap_lower"]

    df["long_entry"] = crossed_above(c, upper).fillna(False).astype(bool)
    df["short_entry"] = crossed_below(c, lower).fillna(False).astype(bool)
    df["long_exit"] = crossed_below(c, vwap).fillna(False).astype(bool)
    df["short_exit"] = crossed_above(c, vwap).fillna(False).astype(bool)
    return df
