"""NR4 volatility-expansion signals.

Long: the close of the bar IMMEDIATELY after an NR4 bar is
above the NR4 high (c[i+1] > nr4_high). Short: that bar's
close is below the NR4 low. If the next bar closes inside
the bracket, the setup expires -- no entry, ever, from that
bracket.

Entries are LEVEL conditions on the armed bracket, not
crosses: the bracket is live for exactly one bar after the
NR4 bar, so a level condition can fire at most once per
bracket, and on the NR4 bar itself a close can never exceed
its own bar's high (or fall below its own low), so writing
the bracket columns on the NR4 bar adds no entries. (A
crossed_above / crossed_below formulation is exactly
equivalent here -- the previous bar's close is always
inside or at the bracket -- but the level form is the
specification as written.)

Exit: the opposite entry signal. long_exit = short_entry
and short_exit = long_entry, so a fresh NR4 breakout in
the opposite direction closes the open trade at the next
bar's open (the harness also flips into the new position
on that bar). The house 2xATR hard stop / 3xATR trail sit
behind these exits, and the 24-bar max hold caps a trade
that never resolves.

Signal columns are boolean, no NaN, no lookahead
(execution at next-bar open is handled by the harness).
"""

import numpy as np
import pandas as pd


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"].to_numpy(float)
    armed = df["nr4_armed"].fillna(False).to_numpy(bool)
    nr4_high = df["nr4_high"].to_numpy(float)
    nr4_low = df["nr4_low"].to_numpy(float)
    # NaN comparisons are False, so unarmed bars never fire.
    long_entry = armed & (c > nr4_high)
    short_entry = armed & (c < nr4_low)
    # A single close cannot be both above the bracket high and
    # below the bracket low, so both can never fire together.
    df["long_entry"] = long_entry
    df["short_entry"] = short_entry
    df["long_exit"] = short_entry.copy()
    df["short_exit"] = long_entry.copy()
    return df
