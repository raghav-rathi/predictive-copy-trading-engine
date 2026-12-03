"""Moving Average Ribbon signals.

Long entry:  the ribbon is fully ordered ascending
             (rib_1 > rib_2 > ... > rib_8) AND the close is above
             the fastest EMA (rib_1), on the first bar the regime
             appears (edge into the ordered state).
Short entry: the mirror — fully descending order AND the close
             below the fastest EMA, on the first bar of the regime.
Long exit:   the fastest EMA crosses below the second-fastest
             (rib_1 < rib_2) — the ribbon order breaks.
Short exit:  the fastest EMA crosses above the second-fastest.

Entries are edge-based: one entry per ordered regime, not one
per bar while the ribbon stays ordered. Exits watch only the
two fastest lines because they are the first to tangle when a
trend turns — waiting for the whole ribbon to invert would
give the move back.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    ribs = [df[f"rib_{k}"] for k in range(1, 9)]
    c = df["c"]

    asc = ribs[0] > ribs[1]
    for fast, slow in zip(ribs[1:-1], ribs[2:]):
        asc = asc & (fast > slow)
    desc = ribs[0] < ribs[1]
    for fast, slow in zip(ribs[1:-1], ribs[2:]):
        desc = desc & (fast < slow)

    asc_prev = asc.shift(1).fillna(False)
    desc_prev = desc.shift(1).fillna(False)

    df["long_entry"] = (asc & (c > ribs[0]) & ~asc_prev).fillna(False).astype(bool)
    df["short_entry"] = (desc & (c < ribs[0]) & ~desc_prev).fillna(False).astype(bool)
    df["long_exit"] = crossed_below(ribs[0], ribs[1]).fillna(False).astype(bool)
    df["short_exit"] = crossed_above(ribs[0], ribs[1]).fillna(False).astype(bool)
    return df
