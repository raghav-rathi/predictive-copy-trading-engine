"""Three Black Crows indicators.

Per-bar crow flags, all pure functions of bars up to and
including the current bar (no lookahead):

    range          -- H - L
    body           -- O - C (positive on a down candle)
    body_frac      -- body / range (0 when range == 0)
    close_pos      -- (C - L) / range (0 when range == 0)
    long_bodied_down -- C < O AND body >= 60% of range AND
                        close in the bottom 25% of the range.
                        Guarded: range == 0 -> False.
    opens_within_prior_body -- O[i] lies inside bar i-1's
                        body, i.e. min(C[i-1], O[i-1]) <= O[i]
                        <= max(C[i-1], O[i-1]).
    closes_below_prior      -- C[i] < C[i-1]
    three_black_crows       -- bars i-2, i-1, i are each
                        long-bodied down candles, closes
                        strictly descend (C[i] < C[i-1] <
                        C[i-2]), and bars i-1 and i each open
                        within the prior candle's body.
    three_black_crows_relaxed -- same, but WITHOUT the
                        opens-within-prior-body rule
                        (diagnostic variant only; see
                        CALIBRATION.md).
    atr14          -- Wilder ATR(14) for risk.
"""

import numpy as np
import pandas as pd

from strategies import base as B

ATR_N = 14
BODY_FRAC_MIN = 0.60   # body >= 60% of the bar's range
CLOSE_POS_MAX = 0.25   # close in the bottom 25% of the range


def add_indicators(df: pd.DataFrame, atr_n: int = ATR_N) -> pd.DataFrame:
    df = df.copy()
    o = df["o"]
    h = df["h"]
    l = df["l"]
    c = df["c"]

    rng = h - l
    body = o - c
    safe_rng = rng.where(rng > 0, np.nan)
    df["range"] = rng
    df["body"] = body
    df["body_frac"] = (body / safe_rng).fillna(0.0)
    df["close_pos"] = ((c - l) / safe_rng).fillna(0.0)

    df["long_bodied_down"] = (
        (c < o)
        & (rng > 0)
        & (body >= BODY_FRAC_MIN * rng)
        & ((c - l) <= CLOSE_POS_MAX * rng)
    )

    lo = pd.concat([c.shift(1), o.shift(1)], axis=1).min(axis=1)
    hi = pd.concat([c.shift(1), o.shift(1)], axis=1).max(axis=1)
    df["opens_within_prior_body"] = (o >= lo) & (o <= hi)
    df["closes_below_prior"] = c < c.shift(1)

    lbd = df["long_bodied_down"]
    lbd1 = lbd.shift(1).fillna(False)
    lbd2 = lbd.shift(2).fillna(False)
    desc = df["closes_below_prior"] & df["closes_below_prior"].shift(1).fillna(False)
    within = df["opens_within_prior_body"] & df["opens_within_prior_body"].shift(1).fillna(False)

    df["three_black_crows"] = lbd & lbd1 & lbd2 & desc & within
    df["three_black_crows_relaxed"] = lbd & lbd1 & lbd2 & desc

    df["atr14"] = B.atr(h, l, c, atr_n)
    return df
