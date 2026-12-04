"""Williams Accumulation/Distribution (WAD) signals.

Long entry:  the WAD oscillator (WAD - SMA(WAD, 13)) crosses
             above 0 AND the close is above EMA(20).
Short entry: the oscillator crosses below 0 AND the close is
             below EMA(20).
Long exit:   the oscillator crosses below 0.
Short exit:  the oscillator crosses above 0.

The EMA(20) filter keeps the strategy from buying a zero
cross that happens while price is still under its medium-term
average (and the mirror for shorts). Exits are pure
oscillator crosses — no EMA condition — so a position is
closed as soon as the accumulation regime flips, even if
price has not yet crossed its EMA.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    osc = df["wad_osc"]
    c = df["c"]
    ema20 = df["ema_20"]

    df["long_entry"] = (
        crossed_above(osc, 0) & (c > ema20)
    ).fillna(False).astype(bool)
    df["short_entry"] = (
        crossed_below(osc, 0) & (c < ema20)
    ).fillna(False).astype(bool)
    df["long_exit"] = crossed_below(osc, 0).fillna(False).astype(bool)
    df["short_exit"] = crossed_above(osc, 0).fillna(False).astype(bool)
    return df
