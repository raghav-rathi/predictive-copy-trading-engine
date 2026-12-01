"""Hammer / hanging man signals: two-sided, with next-bar
confirmation.

Steve Nison, Japanese Candlestick Charting Techniques
(1991); Thomas Bulkowski, Encyclopedia of Candlestick
Charts. The shape is identified on bar i-1 and the
entry fires on bar i, only if bar i confirms:

    shape (bar i-1): range = h - l > 0; body = |c - o|;
        lower_shadow = min(o, c) - l >= 2 x body;
        upper_shadow = h - max(o, c) <= 0.1 x range
        (little/no upper shadow);
        body in the upper third: min(o, c) >=
        l + (2/3) x range.
    hammer:      shape and close below EMA(50) (decline)
    hanging man: shape and close above EMA(50) (rally)

    long_entry  = hammer on bar i-1 and close[i] > high[i-1]
    short_entry = hanging man on bar i-1 and
                  close[i] < low[i-1]
    long_exit   = shape on bar i-1 and close[i] < low[i-1]
                  (confirmed hanging-man shape, no trend
                  filter -- see below)
    short_exit  = shape on bar i-1 and close[i] > high[i-1]

The confirmation bar's close is used, so the entry
signal on bar i uses only data through bar i's close
and executes at bar i+1's open -- one bar later than
an unconfirmed pattern would, which is the price of
the confirmation. A doji-shaped hammer (body 0) counts
as a shape: lower_shadow >= 0 is trivially true, and
the upper-third and upper-shadow tests still bind --
it is a dragonfly doji, the same family.

Exits deliberately drop the trend filter, for the same
reason as in the engulfing engine: an entry is taken
in a decline, so a hanging-man shape that reverses the
trade will usually print before its close has climbed
above EMA(50). The exit is the confirmed opposite
shape itself.

Signal columns are boolean, no NaN, no lookahead:
the shape uses bar i-1 only, the confirmation uses
bar i's close only.
"""

import pandas as pd

LOWER_MULT = 2.0
UPPER_FRAC = 0.1
UPPER_THIRD = 2.0 / 3.0


def add_signals(
    df: pd.DataFrame,
    lower_mult: float = LOWER_MULT,
    upper_frac: float = UPPER_FRAC,
    upper_third: float = UPPER_THIRD,
) -> pd.DataFrame:
    df = df.copy()
    o, h, l, c = df["o"], df["h"], df["l"], df["c"]
    ema = df["ema50"]

    rng = h - l
    body = (c - o).abs()
    lower_shadow = o.where(o < c, c) - l
    upper_shadow = h - o.where(o > c, c)
    body_bottom = o.where(o < c, c)

    shape = (
        (rng > 0)
        & (lower_shadow >= lower_mult * body)
        & (upper_shadow <= upper_frac * rng)
        & (body_bottom >= l + upper_third * rng)
    )

    shape_prev = shape.shift(1)
    close_prev = c.shift(1)
    ema_prev = ema.shift(1)
    high_prev = h.shift(1)
    low_prev = l.shift(1)

    hammer = (shape_prev & (close_prev < ema_prev)).fillna(False)
    hanging = (shape_prev & (close_prev > ema_prev)).fillna(False)
    # Exits: confirmed opposite shape, no trend filter.
    exit_long_shape = (shape_prev & (c < low_prev)).fillna(False)
    exit_short_shape = (shape_prev & (c > high_prev)).fillna(False)

    long_entry = (hammer & (c > high_prev)).fillna(False)
    short_entry = (hanging & (c < low_prev)).fillna(False)

    df["long_entry"] = long_entry.astype(bool)
    df["short_entry"] = short_entry.astype(bool)
    df["long_exit"] = exit_long_shape.astype(bool)
    df["short_exit"] = exit_short_shape.astype(bool)
    return df
