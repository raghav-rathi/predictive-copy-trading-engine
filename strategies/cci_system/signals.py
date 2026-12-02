"""CCI +/-100 breakout (thrust) signals.

Long entry:  CCI crosses ABOVE +100 — momentum thrust to the upside.
Short entry: CCI crosses BELOW -100 — momentum thrust to the downside.
Long exit:   CCI crosses back BELOW +100 (thrust has faded inside).
Short exit:  CCI crosses back ABOVE -100.

This is the breakout reading of Lambert's CCI, not the
mean-reversion reading: cci_extreme enters on the RETURN through
+/-100 and exits at zero; cci_zero_cross trades the zero line
with an SMA(50) filter. Here the level crossing itself is the
trade, and the exit is the loss of the level — a long that can
no longer hold CCI above +100 has lost its thrust.

Entries are edge-based (a cross), not level-based: a CCI that
stays above +100 for many bars enters only on the bar it first
crosses the level. Exits are edge-based the same way.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below
from strategies.cci_system.indicators import LOWER, UPPER


def add_signals(df: pd.DataFrame, upper: float = UPPER,
                lower: float = LOWER) -> pd.DataFrame:
    df = df.copy()
    cci = df["cci"]

    df["long_entry"] = crossed_above(cci, upper).fillna(False).astype(bool)
    df["short_entry"] = crossed_below(cci, lower).fillna(False).astype(bool)
    df["long_exit"] = crossed_below(cci, upper).fillna(False).astype(bool)
    df["short_exit"] = crossed_above(cci, lower).fillna(False).astype(bool)
    return df
