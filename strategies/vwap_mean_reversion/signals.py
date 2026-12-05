"""Session VWAP mean-reversion signals (ADX regime filter).

Long entry:  close below the lower band (VWAP - 2 sigma) AND
             Wilder ADX(14) < 22 — fire on the first bar both
             conditions hold (edge-based).
Short entry: close above the upper band (VWAP + 2 sigma) AND
             ADX(14) < 22 — mirror.
Long exit:   close back to VWAP (close >= VWAP) OR ADX > 25.
Short exit:  close back to VWAP (close <= VWAP) OR ADX > 25.

Entries and exits can never coincide: a long entry needs close
below VWAP - 2 sigma with ADX < 22, while a long exit needs
close at/above VWAP or ADX > 25 (and the mirror for shorts).

All conditions read bar-i data; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

ADX_ENTER = 22.0
ADX_EXIT = 25.0


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"].to_numpy(dtype=float)
    vwap = df["vwap"].to_numpy(dtype=float)
    upper = df["vwap_upper"].to_numpy(dtype=float)
    lower = df["vwap_lower"].to_numpy(dtype=float)
    adx = df["adx"].to_numpy(dtype=float)

    long_cond = (c < lower) & (adx < ADX_ENTER)
    short_cond = (c > upper) & (adx < ADX_ENTER)

    long_prev = np.concatenate([[False], long_cond[:-1]])
    short_prev = np.concatenate([[False], short_cond[:-1]])

    df["long_entry"] = (long_cond & ~long_prev).astype(bool)
    df["short_entry"] = (short_cond & ~short_prev).astype(bool)
    df["long_exit"] = ((c >= vwap) | (adx > ADX_EXIT)).astype(bool)
    df["short_exit"] = ((c <= vwap) | (adx > ADX_EXIT)).astype(bool)
    return df
