"""Permutation entropy regime-filter signals.

Long entry:  EMA(12) crosses above EMA(26) while normalized
             permutation entropy < 0.75 (structured regime).
Short entry: EMA(12) crosses below EMA(26) while PE < 0.75.
Long exit:   opposite cross, or PE rising above 0.85.
Short exit:  opposite cross, or PE rising above 0.85.

In high-entropy regimes the strategy is flat: no entries fire
while PE >= 0.75, and an open position is exited if PE rises
above 0.85. Entries are edge-based (the EMA cross bar only).

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below
from strategies.entropy_regime.indicators import PE_ENTER, PE_EXIT


def add_signals(df: pd.DataFrame, pe_enter: float = PE_ENTER,
                pe_exit: float = PE_EXIT) -> pd.DataFrame:
    df = df.copy()
    fast = df["ema_12"]
    slow = df["ema_26"]
    pe = df["pe"]

    structured = pe < pe_enter
    noisy = pe > pe_exit
    df["long_entry"] = (crossed_above(fast, slow) & structured).fillna(False).astype(bool)
    df["short_entry"] = (crossed_below(fast, slow) & structured).fillna(False).astype(bool)
    df["long_exit"] = (crossed_below(fast, slow) | noisy).fillna(False).astype(bool)
    df["short_exit"] = (crossed_above(fast, slow) | noisy).fillna(False).astype(bool)
    return df
