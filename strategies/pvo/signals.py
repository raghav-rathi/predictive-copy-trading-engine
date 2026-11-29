"""Percentage Volume Oscillator (PVO) signals.

Shipped config (fixed before any backtest):

    long_entry  -- PVO crosses above 0
    short_entry -- PVO crosses below 0
    long_exit   -- PVO crosses below its 9-period signal line
    short_exit  -- PVO crosses above its 9-period signal line

The signal line is used for exit confirmation only, NOT for
entries. The harness executes a signal on bar i at bar i+1's
open.

Diagnostic variant (calibration only; shipped config is the
defaults): ``entry_mode="signal"`` moves entries onto the
signal line as well -- long_entry on PVO crossing above the
signal line, short_entry on PVO crossing below it; exits
unchanged. See CALIBRATION.md.

Signal columns are boolean, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

from strategies import base as B


def add_signals(df: pd.DataFrame, entry_mode: str = "zero") -> pd.DataFrame:
    if entry_mode not in ("zero", "signal"):
        raise ValueError(f"entry_mode must be 'zero' or 'signal', got {entry_mode!r}")
    df = df.copy()
    pvo = df["pvo"]
    sig = df["pvo_signal"]
    if entry_mode == "zero":
        long_entry = B.crossed_above(pvo, 0)
        short_entry = B.crossed_below(pvo, 0)
    else:  # "signal" -- diagnostic only
        long_entry = B.crossed_above(pvo, sig)
        short_entry = B.crossed_below(pvo, sig)
    long_exit = B.crossed_below(pvo, sig)
    short_exit = B.crossed_above(pvo, sig)

    df["long_entry"] = long_entry.fillna(False).astype(bool)
    df["short_entry"] = short_entry.fillna(False).astype(bool)
    df["long_exit"] = long_exit.fillna(False).astype(bool)
    df["short_exit"] = short_exit.fillna(False).astype(bool)
    return df
