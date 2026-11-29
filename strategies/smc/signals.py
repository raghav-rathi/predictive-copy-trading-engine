"""Smart Money Concepts signals: order-block retest entries, CHoCH exits.

    long_entry  -- after a bullish BOS/CHoCH within the last 20 bars,
                   the first bar whose close lands back inside the
                   bullish order-block zone (ob_low <= c <= ob_high).
                   One entry per event: the first retest bar consumes
                   the event; a later retest of the same block does
                   not re-enter.
    short_entry -- mirror on the bearish order-block zone.
    long_exit   -- bearish CHoCH (close below the last swing low
                   while structure was uptrend).
    short_exit  -- bullish CHoCH.

A newer BOS/CHoCH replaces any pending (unconsumed) event: the
most recent break governs, with a fresh 20-bar window and its own
order block. An event whose order-block search found no opposing
candle within 100 bars carries no zone and clears the pending
event. A retest is only checked on bars after the event bar (the
break bar itself closes beyond the swing level, hence above a
bullish block / below a bearish one, so it can never be inside
its own zone).

Signal columns are boolean, no NaN, no lookahead: the pending
event, its zone, and its expiry are all functions of bars <= i.

Variants (calibration only; shipped config is the defaults):
    bos_entries   -- entries may come from BOS events
    choch_entries -- entries may come from CHoCH events
Exits are always the CHoCH flags, in every variant.
"""

import numpy as np
import pandas as pd

RETEST_WINDOW = 20


def add_signals(
    df: pd.DataFrame,
    retest_window: int = RETEST_WINDOW,
    bos_entries: bool = True,
    choch_entries: bool = True,
) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    c = df["c"].to_numpy(float)
    bos_bull = df["bos_bull"].to_numpy(bool)
    bos_bear = df["bos_bear"].to_numpy(bool)
    choch_bull = df["choch_bull"].to_numpy(bool)
    choch_bear = df["choch_bear"].to_numpy(bool)
    ob_high = df["ob_high"].to_numpy(float)
    ob_low = df["ob_low"].to_numpy(float)
    ob_dir = df["ob_dir"].to_numpy(int)

    long_entry = np.zeros(n, dtype=bool)
    short_entry = np.zeros(n, dtype=bool)

    # Pending event: (direction, ob_low, ob_high, event_bar).
    pending = None
    for i in range(n):
        bull_event = (bos_bull[i] and bos_entries) or (
            choch_bull[i] and choch_entries
        )
        bear_event = (bos_bear[i] and bos_entries) or (
            choch_bear[i] and choch_entries
        )
        if bull_event:
            if ob_dir[i] == 1 and np.isfinite(ob_low[i]) and np.isfinite(ob_high[i]):
                pending = (1, float(ob_low[i]), float(ob_high[i]), i)
            else:
                pending = None
        elif bear_event:
            if ob_dir[i] == -1 and np.isfinite(ob_low[i]) and np.isfinite(ob_high[i]):
                pending = (-1, float(ob_low[i]), float(ob_high[i]), i)
            else:
                pending = None

        if pending is not None:
            d, lo, hi, ebar = pending
            if i - ebar > retest_window:
                pending = None
            elif i > ebar and lo <= c[i] <= hi:
                if d == 1:
                    long_entry[i] = True
                else:
                    short_entry[i] = True
                pending = None

    df["long_entry"] = long_entry
    df["short_entry"] = short_entry
    df["long_exit"] = choch_bear.copy()
    df["short_exit"] = choch_bull.copy()
    return df
