"""Volume Price Confirmation Indicator (VPCI) signals.

Long entry:  VPCI crosses above its signal line while VPCI > 0
             (volume confirms an up-move).
Short entry: VPCI crosses below its signal line while VPCI < 0
             (volume confirms a down-move).
Long exit:   VPCI crosses below its signal line.
Short exit:  VPCI crosses above its signal line.

The sign condition on entries keeps the strategy from buying
a signal-line cross that happens while VPCI is still negative
(i.e. volume still confirming distribution), and the mirror
for shorts. Exits are pure crosses — no sign condition — so a
position closes as soon as volume stops confirming its
direction, even if VPCI has not yet changed sign.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    vpci = df["vpci"]
    sig = df["vpci_signal"]

    df["long_entry"] = (
        crossed_above(vpci, sig) & (vpci > 0)
    ).fillna(False).astype(bool)
    df["short_entry"] = (
        crossed_below(vpci, sig) & (vpci < 0)
    ).fillna(False).astype(bool)
    df["long_exit"] = crossed_below(vpci, sig).fillna(False).astype(bool)
    df["short_exit"] = crossed_above(vpci, sig).fillna(False).astype(bool)
    return df
