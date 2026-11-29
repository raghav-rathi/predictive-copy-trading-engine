"""Murrey Math octave-grid signals: fade the extremes on rejection.

    long_entry  -- the close crosses back ABOVE the 0/8 level
                   after having closed below it within the last
                   3 bars: price probed below the octave bottom
                   and rejected it (bottom fade).
    short_entry -- mirror: the close crosses back BELOW the 8/8
                   level after having closed above it within the
                   last 3 bars (top fade).
    long_exit   -- the close crosses above the 4/8 magnet level.
    short_exit  -- the close crosses below the 4/8 magnet level.

A plain touch is not an entry: the close must actually have
been on the far side of the level within the last 3 bars and
then cross back. The extended -2/8 / +2/8 levels are
diagnostic context only -- the shipped entries fade 0/8 and
8/8, not the extended levels.

The house 2xATR hard stop / 3xATR trail sit behind the
4/8 exits, with a 48-bar max hold.

Note on the frame (see indicators.py / CALIBRATION.md): the
levels are the trailing 64-bar frame lagged one bar, so a
probe bar's own low drags the 0/8 level down to that low on
the next bar. The "cross back above" is therefore measured
against the updated frame: in practice the entry fires on
the first close back above the probe bar's low. This is the
direct implementation of the brief's rule, not a filter.

Signal columns are boolean, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below

PROBE_BARS = 3


def add_signals(df: pd.DataFrame, probe_bars: int = PROBE_BARS) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    lvl0 = df["murrey_0_8"]
    lvl4 = df["murrey_4_8"]
    lvl8 = df["murrey_8_8"]

    # Close on the far side of the extreme level within the
    # last `probe_bars` bars (each bar judged against its own
    # frame -- all causal, no lookahead).
    below_recent = pd.Series(False, index=df.index)
    above_recent = pd.Series(False, index=df.index)
    for k in range(1, probe_bars + 1):
        below_recent |= (c.shift(k) < lvl0.shift(k)).fillna(False)
        above_recent |= (c.shift(k) > lvl8.shift(k)).fillna(False)

    long_entry = (crossed_above(c, lvl0) & below_recent).fillna(False)
    short_entry = (crossed_below(c, lvl8) & above_recent).fillna(False)
    long_exit = crossed_above(c, lvl4).fillna(False)
    short_exit = crossed_below(c, lvl4).fillna(False)

    df["long_entry"] = long_entry.astype(bool)
    df["short_entry"] = short_entry.astype(bool)
    df["long_exit"] = long_exit.astype(bool)
    df["short_exit"] = short_exit.astype(bool)
    return df
