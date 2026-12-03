"""On-Balance Volume trend system signals.

Long entry:  OBV direction flips to rising (obv_dir crosses to +1)
             AND close > SMA(20).
Short entry: OBV direction flips to falling (obv_dir crosses to -1)
             AND close < SMA(20).
Long exit:   OBV direction flips to falling (obv_dir == -1).
Short exit:  OBV direction flips to rising (obv_dir == +1).

Entries are edge-based (the flip bar only); exits are
level-based so a trade closes as soon as OBV turns against
it, even if the flip happened while the trade was already on.
An unchanged close (obv_dir == 0) is neither an entry nor
an exit.

All conditions read bar-i closes/volumes; the harness
executes at bar i+1's open. Boolean columns, no NaN, no
lookahead.
"""

import pandas as pd


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    sma = df["sma20"]
    d = df["obv_dir"]
    prev_d = d.shift(1)

    flip_up = (d == 1) & (prev_d != 1)
    flip_down = (d == -1) & (prev_d != -1)

    df["long_entry"] = (flip_up & (c > sma)).fillna(False).astype(bool)
    df["short_entry"] = (flip_down & (c < sma)).fillna(False).astype(bool)
    df["long_exit"] = (d == -1).fillna(False).astype(bool)
    df["short_exit"] = (d == 1).fillna(False).astype(bool)
    return df
