"""Renko brick-range breakout signals: 20-brick Donchian breakout.

The levels are judged against the PRIOR bar's values (shift(1)),
so a bar's own brick can never trigger its own breakout:

    long_entry  -- close crosses above renko_top20.shift(1)
                   (breakout above the highest of the last 20
                   completed up-brick tops).
    short_entry -- close crosses below renko_bot20.shift(1)
                   (breakout below the lowest of the last 20
                   completed down-brick bottoms).
    long_exit   -- close crosses below renko_bot20.shift(1)
                   (breakdown through the recent down-brick
                   extreme -- the breakout has failed).
    short_exit  -- close crosses above renko_top20.shift(1).

Because the levels only move when a brick of that side
completes, a breakout needs a genuine round trip: after an
up run the top level freezes while price pulls back and
reverses down, and only a rally back above the old brick
high fires the long entry. In a straight uptrend the level
ratchets up with price and no entry fires -- this is a
breakout system, not a trend-following one.

The house 2xATR stop / 3xATR trail sit behind the signal
exits, with a 200-bar max hold.

Signal columns are boolean, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    top_prev = df["renko_top20"].shift(1)
    bot_prev = df["renko_bot20"].shift(1)

    long_entry = crossed_above(c, top_prev).fillna(False)
    short_entry = crossed_below(c, bot_prev).fillna(False)
    long_exit = crossed_below(c, bot_prev).fillna(False)
    short_exit = crossed_above(c, top_prev).fillna(False)

    df["long_entry"] = long_entry.astype(bool)
    df["short_entry"] = short_entry.astype(bool)
    df["long_exit"] = long_exit.astype(bool)
    df["short_exit"] = short_exit.astype(bool)
    return df
