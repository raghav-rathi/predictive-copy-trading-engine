"""Volume Spike signals: fade the volume climax, two-sided.

Bulkowski volume climax + Tom Williams VSA "climax" bar.
A climax bar on bar i:

    v[i] >= 2.5 x vol_ma20[i]   (volume, 20-bar average)
    AND range[i] >= 1.5 x range_med20[i]  (bar range, 20-bar median)

Direction of the fade is read off the close's position
inside the climax bar's range:

    selling climax: down bar (c < o) closing in the UPPER
        half of its range -- sellers exhausted, lows
        rejected -> fade long.
    buying climax:  up bar (c > o) closing in the LOWER
        half of its range -- buyers exhausted, highs
        rejected -> fade short.

The next bar must confirm in the fade direction: its
close beyond the climax bar's midpoint. The signal
fires on the confirmation bar (i+1), using only bars
through i+1, and executes at bar i+2's open per the
house convention.

    long_entry  = selling climax on bar i, confirmed by
                  bar i+1 closing above the climax
                  midpoint.
    short_entry = buying climax on bar i, confirmed by
                  bar i+1 closing below the climax
                  midpoint.

Exits (signal-level, behind the 2xATR stop / 3xATR
trail): the fade thesis fails when the close crosses
back beyond the climax bar's extreme -- below the
climax low for a long, above the climax high for a
short. That extreme is frozen at the entry-signal bar
and carried forward (columns
`volume_spike_long_level` / `volume_spike_short_level`).
An opposite confirmed climax also exits the position
(the harness flips into the opposite fade on the same
open).

An entry and an exit can never fire on the same bar:
exits require a level already in force on the prior
bar, and are blocked on a bar where the level was
just (re)set.

Signal columns are boolean, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

from strategies.base import crossed_above, crossed_below

VOL_MULT = 2.5
RANGE_MULT = 1.5


def add_signals(
    df: pd.DataFrame,
    vol_mult: float = VOL_MULT,
    range_mult: float = RANGE_MULT,
) -> pd.DataFrame:
    df = df.copy()
    o, h, l, c, v = df["o"], df["h"], df["l"], df["c"], df["v"]
    rng = h - l
    mid = (h + l) / 2.0

    climax = (v >= vol_mult * df["vol_ma20"]) & (
        rng >= range_mult * df["range_med20"]
    )
    sell_climax = climax & (c < o) & (c > mid)
    buy_climax = climax & (c > o) & (c < mid)

    # Confirmation on the next bar: close beyond the
    # climax bar's midpoint, in the fade direction.
    prev_mid = mid.shift(1)
    prev_sell = sell_climax.shift(1).fillna(False)
    prev_buy = buy_climax.shift(1).fillna(False)
    long_entry = (prev_sell & (c > prev_mid)).fillna(False).astype(bool)
    short_entry = (prev_buy & (c < prev_mid)).fillna(False).astype(bool)

    # Invalidation levels: the climax bar's extreme,
    # frozen at the entry-signal bar and carried forward.
    climax_low = pd.Series(
        np.where(long_entry, l.shift(1), np.nan), index=df.index
    ).ffill()
    climax_high = pd.Series(
        np.where(short_entry, h.shift(1), np.nan), index=df.index
    ).ffill()
    df["volume_spike_long_level"] = climax_low
    df["volume_spike_short_level"] = climax_high

    long_exit = (
        (crossed_below(c, climax_low) | short_entry)
        & ~long_entry
        & (climax_low == climax_low.shift(1))
    ).fillna(False)
    short_exit = (
        (crossed_above(c, climax_high) | long_entry)
        & ~short_entry
        & (climax_high == climax_high.shift(1))
    ).fillna(False)

    df["long_entry"] = long_entry
    df["short_entry"] = short_entry
    df["long_exit"] = long_exit.astype(bool)
    df["short_exit"] = short_exit.astype(bool)
    return df
