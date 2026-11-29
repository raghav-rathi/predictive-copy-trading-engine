"""Toby Crabel opening-range breakout signals (BREAKOUT direction).

Entry, within the first 5 bars after the range completes
(the 04:00-08:00 UTC bars): LONG when a bar closes above
OR_high AND that bar's true range (H-L) is at least the
Stretch; SHORT when a bar closes below OR_low AND its
range is at least the Stretch. One entry per day per side
at most (first qualifying bar only). The entry condition
is a level condition on the close, not a cross: a
breakout that closes on the 04:00 bar itself is picked
up (unlike the fade, which needs a prior-bar level to
detect a cross).

Exit: LONG exits on a close below OR_low (failed
breakout) or when the next day's range completes (the
04:00 bar of the next UTC day, when the new range is
exposed); SHORT mirrors on a close above OR_high. The
house 2xATR hard stop / 3xATR trail sit behind these
exits, and the 24-bar max hold caps a trade that never
resolves. Note the next-day reset and the 24-bar max
hold roughly coincide (entry at 05:00-09:00 open, reset
at the next day's 04:00-bar signal -> 05:00 open).

Signal columns are boolean, no NaN, no lookahead
(execution at next-bar open is handled by the harness).
"""

import numpy as np
import pandas as pd

ENTRY_BARS = 5  # 04:00-08:00 UTC, the first 5 bars after the range completes


def add_signals(df: pd.DataFrame, entry_bars: int = ENTRY_BARS,
                stretch_filter: bool = True) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    ts = pd.to_datetime(df["t"], unit="ms", utc=True)
    hour = ts.dt.hour.to_numpy()
    day = ts.dt.floor("D").to_numpy()
    c = df["c"].to_numpy(float)
    h = df["h"].to_numpy(float)
    l = df["l"].to_numpy(float)
    or_high = df["or_high"].to_numpy(float)
    or_low = df["or_low"].to_numpy(float)
    stretch = df["stretch"].to_numpy(float)
    bar_range = h - l

    # Raw breakout levels (any bar from 04:00 on, diagnostic).
    or_break_up = (c > or_high).astype(bool)
    or_break_down = (c < or_low).astype(bool)
    # NaN comparisons are False already; make it explicit.
    or_break_up = np.where(np.isnan(or_high), False, or_break_up)
    or_break_down = np.where(np.isnan(or_low), False, or_break_down)

    in_window = (hour >= 4) & (hour < 4 + entry_bars)
    if stretch_filter:
        big_enough = bar_range >= stretch  # NaN stretch -> False
    else:
        big_enough = np.ones(n, dtype=bool)
    long_raw = in_window & or_break_up & big_enough
    short_raw = in_window & or_break_down & big_enough

    # One entry per day per side at most: first qualifying
    # bar only. Both sides on one bar are impossible
    # (c > or_high and c < or_low cannot both hold).
    long_entry = np.zeros(n, dtype=bool)
    short_entry = np.zeros(n, dtype=bool)
    cur_day = None
    long_done = False
    short_done = False
    for i in range(n):
        if day[i] != cur_day:
            cur_day = day[i]
            long_done = False
            short_done = False
        if long_raw[i] and not long_done:
            long_entry[i] = True
            long_done = True
        if short_raw[i] and not short_done:
            short_entry[i] = True
            short_done = True

    # Exits: failed breakout (close back across the
    # opposite OR level) or the next day's range completing
    # (the 04:00 bar, when the new day's range is exposed).
    # Exits are judged before entries on the same bar, so a
    # 04:00 bar can exit yesterday's trade and enter a fresh
    # one; a position entered today cannot self-exit at its
    # own 04:00 bar (it is recorded after the exit check).
    long_exit = np.zeros(n, dtype=bool)
    short_exit = np.zeros(n, dtype=bool)
    held_long = False
    held_short = False
    for i in range(n):
        next_day_reset = hour[i] == 4
        if held_long and (c[i] < or_low[i] or next_day_reset):
            long_exit[i] = True
            held_long = False
        if held_short and (c[i] > or_high[i] or next_day_reset):
            short_exit[i] = True
            held_short = False
        if not held_long and long_entry[i]:
            held_long = True
        if not held_short and short_entry[i]:
            held_short = True

    df["or_break_up"] = or_break_up
    df["or_break_down"] = or_break_down
    df["long_entry"] = long_entry
    df["short_entry"] = short_entry
    df["long_exit"] = long_exit
    df["short_exit"] = short_exit
    return df
