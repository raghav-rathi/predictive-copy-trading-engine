"""Cross-sectional momentum signals (Jegadeesh & Titman 1993).

Per coin, from the mom_rank column produced by
indicators.add_indicators_multi:

    long_entry  -- mom_rank BECOMES 1 on this bar AND mom72 > 0
    short_entry -- mom_rank BECOMES 3 on this bar AND mom72 < 0
    long_exit   -- mom_rank != 1
    short_exit  -- mom_rank != 3

"Becomes" = the rank differs from the prior bar's rank (or
the first bar on which the rank is valid -- a rank appearing
out of NaN counts as a change). Rebalancing is therefore
event-driven on rank changes, not calendar-based: a coin
keeps its position while it keeps its rank, and exits the
moment it loses it.

Signal columns are boolean, no NaN, no lookahead. Bars
before mom is valid (rank NaN) never fire an entry; exits
are False there too (there can be no open position before
the warmup anyway).
"""

import numpy as np
import pandas as pd


def add_signals_multi(frames: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Add boolean signal columns to each coin's frame.

    ``frames`` maps coin -> indicator-augmented DataFrame
    (output of indicators.add_indicators_multi). Returns a
    new dict of copies.
    """
    out: dict[str, pd.DataFrame] = {}
    for coin, df in frames.items():
        d = df.copy()
        n = len(d)
        rank = d["mom_rank"]
        mom = d["mom72"]
        prev = rank.shift(1)
        valid = rank.notna()
        became = valid & ((prev != rank) | prev.isna())
        long_entry = (became & (rank == 1) & (mom > 0)).fillna(False)
        short_entry = (became & (rank == 3) & (mom < 0)).fillna(False)
        long_exit = (valid & (rank != 1)).fillna(False)
        short_exit = (valid & (rank != 3)).fillna(False)
        d["long_entry"] = long_entry.astype(bool)
        d["short_entry"] = short_entry.astype(bool)
        d["long_exit"] = long_exit.astype(bool)
        d["short_exit"] = short_exit.astype(bool)
        out[coin] = d
    return out


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    """Single-coin alias; the SPEC contract is add_signals_multi."""
    return add_signals_multi({"BTC": df})["BTC"]
