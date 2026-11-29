"""Balance of Power signals — zero-cross of the smoothed BOP.

    long_entry  -- smoothed BOP crosses above 0 (buyers take control)
    short_entry -- smoothed BOP crosses below 0 (sellers take control)
    long_exit   -- smoothed BOP crosses below 0 (same bar as short_entry)
    short_exit  -- smoothed BOP crosses above 0 (same bar as long_entry)

Entries are CROSS-based, so each flip fires on exactly one bar and
cannot re-fire while the line stays on one side of zero. Exits are
the opposite cross: a long is exited on the bar the line flips
negative, which is also the bar a short would be entered (the
harness exits first, then enters, at the next bar's open, so the
legs do not collide).

The harness executes a signal on bar i at bar i+1's open, so the
position flips one bar after the zero-cross prints.

Signal columns are boolean, no NaN, no lookahead.
"""

import pandas as pd

from strategies import base as B


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    bop = df["bop"]
    df["long_entry"] = B.crossed_above(bop, 0).fillna(False).astype(bool)
    df["short_entry"] = B.crossed_below(bop, 0).fillna(False).astype(bool)
    df["long_exit"] = B.crossed_below(bop, 0).fillna(False).astype(bool)
    df["short_exit"] = B.crossed_above(bop, 0).fillna(False).astype(bool)
    return df
