"""Engulfing signals: two-sided bullish/bearish engulfing.

Thomas Bulkowski, Encyclopedia of Candlestick Charts;
StockCharts candlestick dictionary (Engulfing Pattern).
The pattern completes on bar i over candles i-1, i:

    bullish: c1 red (c1 < o1); c2 green (c2 > o2);
             o2 <= c1 and c2 >= o1 (full engulf);
             body2 > body1; close below EMA(50)
             (prior downtrend); v2 > 1.2 x vol_avg20.
    bearish: mirror image; close above EMA(50)
             (prior uptrend); same volume filter.

    long_entry  = bullish engulfing on bar i
    short_entry = bearish engulfing on bar i
    long_exit   = bearish engulfing SHAPE on bar i
                  (no trend filter -- see below)
    short_exit  = bullish engulfing SHAPE on bar i

The volume filter is shipped ON (the brief's rule);
CALIBRATION.md shows the diagnostic with it off. The
engulfing bar's volume is compared against the
20-bar average through the PRIOR bar, so the bar
never benchmarks itself.

Exits deliberately drop the trend filter: an entry
is taken in a downtrend, so by construction the
close is below EMA(50) at entry, and a bearish
engulfing that reverses the trade will usually print
before the close has climbed back above EMA(50).
Requiring the trend filter on the exit would make
the exit nearly unreachable and leave the trade to
the stop/trail alone. The exit is the reversal
pattern itself -- shape plus the same volume filter
-- which is the point of the signal.

Signal columns are boolean, no NaN, no lookahead:
every comparison uses bars i-1 and i only, and the
trend/volume filters use values known at bar i's close.
"""

import pandas as pd

VOL_MULT = 1.2


def add_signals(df: pd.DataFrame, vol_mult: float = VOL_MULT) -> pd.DataFrame:
    df = df.copy()
    o, c, v = df["o"], df["c"], df["v"]
    ema = df["ema50"]
    vol_avg = df["vol_avg20"]

    o1, c1 = o.shift(1), c.shift(1)
    o2, c2 = o, c

    body1 = (o1 - c1).abs()
    body2 = (o2 - c2).abs()
    vol_ok = v > vol_mult * vol_avg

    shape_bull = (
        (c1 < o1) & (c2 > o2) & (o2 <= c1) & (c2 >= o1) & (body2 > body1)
    )
    shape_bear = (
        (c1 > o1) & (c2 < o2) & (o2 >= c1) & (c2 <= o1) & (body2 > body1)
    )

    bullish = (shape_bull & (c < ema) & vol_ok).fillna(False)
    bearish = (shape_bear & (c > ema) & vol_ok).fillna(False)
    # Exits: opposite shape + volume, no trend filter.
    exit_long = (shape_bear & vol_ok).fillna(False)
    exit_short = (shape_bull & vol_ok).fillna(False)

    df["long_entry"] = bullish.astype(bool)
    df["short_entry"] = bearish.astype(bool)
    df["long_exit"] = exit_long.astype(bool)
    df["short_exit"] = exit_short.astype(bool)
    return df
