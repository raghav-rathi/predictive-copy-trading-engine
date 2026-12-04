"""Volume Spread Analysis (VSA) signals.

A setup bar alone never enters a trade: the NEXT bar must
confirm in the setup's direction, which cuts churn from
single-bar VSA prints that immediately reverse.

Long entry:  a bull setup (no-supply or stopping-volume bar)
             on the prior bar AND this bar closes up (c > o).
Short entry: a bear setup (no-demand or upthrust bar) on the
             prior bar AND this bar closes down (c < o).
Long exit:   a short entry fires (opposite confirmed setup).
Short exit:  a long entry fires.

Entries are edge-based in the sense that a setup bar only
arms the NEXT bar: a setup that is not confirmed on the
immediately following bar is dropped, not carried. The
bull/bear setups are mutually exclusive by construction
(no-demand is an up bar, no-supply/stopping-volume are down
bars with opposite close-in-range requirements; an upthrust
closes below its midpoint while stopping volume closes above
it), so long_entry and short_entry can never fire together.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    bull_prev = df["bull_setup"].shift(1).fillna(False)
    bear_prev = df["bear_setup"].shift(1).fillna(False)
    close_up = df["c"] > df["o"]
    close_down = df["c"] < df["o"]

    df["long_entry"] = (bull_prev & close_up).fillna(False).astype(bool)
    df["short_entry"] = (bear_prev & close_down).fillna(False).astype(bool)
    df["long_exit"] = df["short_entry"]
    df["short_exit"] = df["long_entry"]
    return df
