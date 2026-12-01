"""Outside Bar signals: mother-bar breakout, two-sided.

Al Brooks, Reading Price Charts Bar by Bar; Larry
Williams outside-bar concept. An outside bar (mother
bar) fully engulfs the prior bar's range:

    h[i] > h[i-1] and l[i] < l[i-1]
    and (h[i] - l[i]) >= 1.3 x median range of the prior
    20 bars (column med_range20, already shifted)

The mother bar's high/low are frozen at the outside bar
and carried forward (`ob_high`, `ob_low`) until a newer
outside bar replaces them.

    long_entry  -- close crosses above the mother high,
                   only when close is above EMA(50)
    short_entry -- close crosses below the mother low,
                   only when close is below EMA(50)
    long_exit   -- close crosses below the mother low
                   (failed long breakout)
    short_exit  -- close crosses above the mother high
                   (failed short breakout)

A close can never be both above the mother high and
below the mother low, so an entry and its own-side exit
cannot fire on the same bar. The 2xATR hard stop /
3xATR trail in risk.py sit behind the failed-breakout
exits, with a 120-bar max hold.

Signal columns are boolean, no NaN, no lookahead: the
outside-bar test uses bars i-1 and i only, and the size
test uses the median of bars i-20..i-1.
"""

import numpy as np
import pandas as pd

from strategies.base import crossed_above, crossed_below

RANGE_MULT = 1.3


def add_signals(df: pd.DataFrame, range_mult: float = RANGE_MULT) -> pd.DataFrame:
    df = df.copy()
    h, l, c = df["h"], df["l"], df["c"]
    ema50 = df["ema50"]
    med = df["med_range20"]

    is_outside = (
        (h > h.shift(1))
        & (l < l.shift(1))
        & ((h - l) >= range_mult * med)
    ).fillna(False)

    # Mother-bar levels: set on the outside bar, carried
    # forward until a newer outside bar replaces them.
    df["ob_high"] = pd.Series(np.where(is_outside, h, np.nan), index=df.index).ffill()
    df["ob_low"] = pd.Series(np.where(is_outside, l, np.nan), index=df.index).ffill()

    df["long_entry"] = (
        crossed_above(c, df["ob_high"]) & (c > ema50)
    ).fillna(False).astype(bool)
    df["short_entry"] = (
        crossed_below(c, df["ob_low"]) & (c < ema50)
    ).fillna(False).astype(bool)
    df["long_exit"] = crossed_below(c, df["ob_low"]).fillna(False).astype(bool)
    df["short_exit"] = crossed_above(c, df["ob_high"]).fillna(False).astype(bool)
    return df
