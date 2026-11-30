"""Renko brick-range breakout indicators.

Renko bricks of size 1.0 * ATR(14), built causally from closes.
State is a single edge level -- the extreme of the current brick
run (top of the last up brick in an up run, bottom of the last
down brick in a down run) -- plus the run direction:

* continuation: a new brick completes when the close moves >= 1
  brick beyond the edge in the run direction (several bricks can
  complete on one bar if the close jumps); the edge advances one
  brick per completed brick.
* reversal: the classic Renko rule -- a reversal costs two boxes.
  From an up run the close must fall >= 2 bricks below the edge
  before a down brick is drawn; that reversal brick spans one
  brick below the old top, so the edge moves 2 bricks and exactly
  ONE reversal brick is recorded (top = old edge - 1 brick,
  bottom = old edge - 2 bricks). Mirror for a down run.

Bricks are contiguous (each new brick sits directly adjacent to
the previous one), so the recorded tops/bottoms are the true
brick extremes. Time is ignored -- only price movement counts.

Per-bar columns (plus Wilder ATR(14) for risk):

    brick        -- brick size = 1.0 * ATR(14)
    renko_top20  -- max of the last 20 completed up-brick tops
    renko_bot20  -- min of the last 20 completed down-brick bottoms
    atr14

Both rolling levels are forward-filled by construction (they only
change when a brick of that side completes) and are NaN until at
least 5 bricks of that side exist. No lookahead: brick state at
bar i depends only on closes through i, and ATR(14) is Wilder
smoothing over bars through i.

DIFFERENT from strategies/renko_trend: that strategy uses
0.5*ATR bricks, a single-brick reversal, and trades direction
flips. This one uses 1.0*ATR bricks, the classic two-box
reversal, and trades 20-brick Donchian-style breakouts of the
recorded brick extremes (see signals.py).
"""

import numpy as np
import pandas as pd

from strategies import base as B

ATR_N = 14
BRICK_ATR_MULT = 1.0
LEVEL_WINDOW = 20
MIN_BRICKS = 5


def _renko_levels(
    closes: np.ndarray, brick: np.ndarray,
    level_window: int = LEVEL_WINDOW, min_bricks: int = MIN_BRICKS,
):
    """Walk closes once; return (top20, bot20) arrays.

    top20[i] = max of the last `level_window` up-brick tops
    completed through bar i (NaN until `min_bricks` up bricks
    exist); bot20[i] = min of the last `level_window` down-brick
    bottoms (NaN until `min_bricks` down bricks exist).
    """
    n = len(closes)
    top20 = np.full(n, np.nan)
    bot20 = np.full(n, np.nan)
    up_tops: list[float] = []
    down_bots: list[float] = []
    started = False
    edge = 0.0
    direction = 0  # +1 up run, -1 down run, 0 no brick yet
    for i in range(n):
        b = brick[i]
        px = closes[i]
        if np.isnan(b) or b <= 0 or np.isnan(px):
            top20[i] = top20[i - 1] if i > 0 else np.nan
            bot20[i] = bot20[i - 1] if i > 0 else np.nan
            continue
        if not started:
            edge, started = px, True
            continue
        if direction >= 0:
            # Up run (or no run yet): continuation up, reversal down.
            while px >= edge + b:
                edge += b
                direction = 1
                up_tops.append(edge)
            if direction == 1 and px <= edge - 2 * b:
                # Two-box reversal: one down brick, edge moves 2 bricks.
                edge -= 2 * b
                direction = -1
                down_bots.append(edge)
                while px <= edge - b:
                    edge -= b
                    down_bots.append(edge)
        if direction <= 0:
            # Down run (or no run yet): continuation down, reversal up.
            while px <= edge - b:
                edge -= b
                direction = -1
                down_bots.append(edge)
            if direction == -1 and px >= edge + 2 * b:
                edge += 2 * b
                direction = 1
                up_tops.append(edge)
                while px >= edge + b:
                    edge += b
                    up_tops.append(edge)
        top20[i] = (
            max(up_tops[-level_window:])
            if len(up_tops) >= min_bricks
            else np.nan
        )
        bot20[i] = (
            min(down_bots[-level_window:])
            if len(down_bots) >= min_bricks
            else np.nan
        )
    return top20, bot20


def add_indicators(
    df: pd.DataFrame,
    atr_n: int = ATR_N,
    brick_atr_mult: float = BRICK_ATR_MULT,
    level_window: int = LEVEL_WINDOW,
    min_bricks: int = MIN_BRICKS,
) -> pd.DataFrame:
    df = df.copy()
    atr = B.atr(df["h"], df["l"], df["c"], atr_n)
    brick = atr * brick_atr_mult
    top20, bot20 = _renko_levels(
        df["c"].to_numpy(dtype=float),
        brick.to_numpy(dtype=float),
        level_window=level_window,
        min_bricks=min_bricks,
    )
    df["brick"] = brick
    df["renko_top20"] = top20
    df["renko_bot20"] = bot20
    df["atr14"] = atr
    return df
