"""Shooting star / inverted hammer signals: two-sided reversal.

Thomas Bulkowski, Encyclopedia of Candlestick Charts;
Steve Nison, Japanese Candlestick Charting Techniques
(1991). The pattern candle on bar i:

    range       = h - l
    body        = |c - o|
    upper sh.   = h - max(o, c)
    lower sh.   = min(o, c) - l
    body_mid    = (max(o, c) + min(o, c)) / 2

    small body in the lower third of the range:
        body <= 0.30 x range
        body_mid <= l + range / 3
    long upper shadow:
        upper shadow >= 2 x body
    little / no lower shadow:
        lower shadow <= 0.25 x body
    non-degenerate body:
        body >= 0.05 x ATR(14)   (a zero-body doji is not
        a shooting star; the floor keeps the shadow
        ratios meaningful)

Trend context (close vs EMA(50) on the pattern bar):

    shooting star   = pattern bar with close above EMA(50)
                      (after a rally)  -> SHORT
    inverted hammer = pattern bar with close below EMA(50)
                      (after a decline) -> LONG

Next-bar confirmation (the signal fires on bar i+1, the
confirmation bar itself, using only data through i+1):

    short_entry = shooting star on bar i AND
                  close(i+1) < low(i)      (close below
                  the star's low)
    long_entry  = inverted hammer on bar i AND
                  close(i+1) > high(i)     (close above
                  the hammer's high)

Exits: the pattern's own extreme is frozen at pattern
completion and carried forward (columns
`shooting_star_long_level` = inverted-hammer low,
`shooting_star_short_level` = star high). long_exit
fires when the close crosses below the long level;
short_exit fires when the close crosses above the
short level. An exit cannot fire on the confirmation
bar itself (the level must already have been in force
on the prior bar) or on a bar where the level was just
(re)set, so an entry and an exit never coincide.

Signal columns are boolean, no NaN, no lookahead: the
pattern test uses bar i only, the confirmation test
uses bars i and i+1, and the exit test uses closes
through bar i against a level set on an earlier bar.
"""

import numpy as np
import pandas as pd

from strategies.base import crossed_above, crossed_below

BODY_MAX_FRAC = 0.30   # body <= 0.30 x range
LOWER_THIRD = 1.0 / 3.0
UPPER_SHADOW_MULT = 2.0
LOWER_SHADOW_MULT = 0.25
BODY_MIN_ATR = 0.05


def add_signals(
    df: pd.DataFrame,
    body_max_frac: float = BODY_MAX_FRAC,
    upper_shadow_mult: float = UPPER_SHADOW_MULT,
    lower_shadow_mult: float = LOWER_SHADOW_MULT,
    body_min_atr: float = BODY_MIN_ATR,
) -> pd.DataFrame:
    df = df.copy()
    o, h, l, c = df["o"], df["h"], df["l"], df["c"]
    atr = df["atr14"]
    ema = df["ema50"]

    rng = h - l
    body = (c - o).abs()
    upper_sh = h - pd.concat([o, c], axis=1).max(axis=1)
    lower_sh = pd.concat([o, c], axis=1).min(axis=1) - l
    body_mid = (pd.concat([o, c], axis=1).max(axis=1) + pd.concat([o, c], axis=1).min(axis=1)) / 2.0

    small_body = body <= body_max_frac * rng
    lower_third = body_mid <= l + rng * LOWER_THIRD
    long_upper = upper_sh >= upper_shadow_mult * body
    small_lower = lower_sh <= lower_shadow_mult * body
    body_ok = body >= body_min_atr * atr

    pattern = (small_body & lower_third & long_upper & small_lower & body_ok).fillna(False)

    rally = (c > ema).fillna(False)
    decline = (c < ema).fillna(False)

    star = pattern & rally        # shooting star (bearish)
    hammer = pattern & decline   # inverted hammer (bullish)

    # Confirmation on the next bar: close below the star's
    # low / above the hammer's high. The signal is stamped
    # on the confirmation bar (i+1).
    star_low = l.where(star)
    hammer_high = h.where(hammer)
    short_entry = (
        (c < star_low.shift(1)) & star.shift(1).fillna(False)
    ).fillna(False)
    long_entry = (
        (c > hammer_high.shift(1)) & hammer.shift(1).fillna(False)
    ).fillna(False)

    # Frozen pattern extremes, carried forward for exits.
    long_level = pd.Series(
        np.where(hammer, l, np.nan), index=df.index
    ).ffill()
    short_level = pd.Series(
        np.where(star, h, np.nan), index=df.index
    ).ffill()
    df["shooting_star_long_level"] = long_level
    df["shooting_star_short_level"] = short_level

    level_unchanged = lambda s: s == s.shift(1)
    long_exit = (
        crossed_below(c, long_level)
        & ~long_entry
        & level_unchanged(long_level)
    ).fillna(False)
    short_exit = (
        crossed_above(c, short_level)
        & ~short_entry
        & level_unchanged(short_level)
    ).fillna(False)

    df["long_entry"] = long_entry.astype(bool)
    df["short_entry"] = short_entry.astype(bool)
    df["long_exit"] = long_exit.astype(bool)
    df["short_exit"] = short_exit.astype(bool)
    return df
