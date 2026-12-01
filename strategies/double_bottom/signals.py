"""Double Bottom signals: W-pattern bullish reversal, long only.

Bulkowski, Encyclopedia of Chart Patterns; Investopedia
double-bottom. The pattern completes over two swing lows:

    swing low -- a new 10-bar low (bar i's low is the
                 minimum of the trailing 10 bars and
                 strictly below the prior 10-bar minimum).
                 Known at the close of bar i: no lookahead.
    bottom 1   -- swing low at bar j1
    rebound    -- the highest high strictly between j1 and
                 j2 (the neckline) sits >= 1.5 x ATR(14)
                 above the lower of the two bottoms
    bottom 2   -- swing low at bar j2 >= 10 bars after j1,
                 with |low2 - low1| / low1 <= 2%, whose
                 bar is a rejection candle (close in the
                 upper half of its range)
    long_entry -- the first hourly close above the
                 neckline after the second bottom confirms,
                 within 40 bars of j2
    long_exit  -- close crosses below the second-bottom
                 low (the pattern stop) or closes above
                 the projected target (neckline + pattern
                 height); the exit level must already have
                 been in force on the prior bar, and can
                 never fire on an entry bar
    short_entry / short_exit = all False (long only)

Pattern state (columns `db_neckline`, `db_bottom`,
`db_target`) is carried forward from the most recent
confirmed pattern. A newer swing low that pairs with
the previous bottom replaces the pattern; a swing low
more than 2% below the current pattern's bottom
invalidates it (the bottom broke). Exits use the levels
of the pattern in force at the time, which may be a
newer pattern than the one the trade entered on.

Signal columns are boolean, no NaN, no lookahead: every
test uses only bars through bar i.
"""

import numpy as np
import pandas as pd

from strategies.base import crossed_below

SWING_N = 10
LOW_TOL = 0.02
MIN_SEP_BARS = 10
PEAK_MULT = 1.5
FRESH_BARS = 40


def add_signals(
    df: pd.DataFrame,
    swing_n: int = SWING_N,
    low_tol: float = LOW_TOL,
    min_sep_bars: int = MIN_SEP_BARS,
    peak_mult: float = PEAK_MULT,
    fresh_bars: int = FRESH_BARS,
) -> pd.DataFrame:
    df = df.copy()
    l = df["l"].to_numpy(dtype=float)
    h = df["h"].to_numpy(dtype=float)
    c = df["c"].to_numpy(dtype=float)
    atr = df["atr14"].to_numpy(dtype=float)
    n = len(df)

    # Swing-low events: a new swing_n-bar low, known at the
    # close of the bar itself (no centered fractal: a
    # centered window would peek swing_n bars ahead).
    low_n = pd.Series(l).rolling(swing_n, min_periods=swing_n).min().to_numpy()
    prev_low_n = np.full(n, np.nan)
    prev_low_n[1:] = low_n[:-1]
    is_event = (
        (~np.isnan(low_n))
        & (l == low_n)
        & (~np.isnan(prev_low_n))
        & (l < prev_low_n)
    )
    event_set = set(np.where(is_event)[0].tolist())

    neck = np.full(n, np.nan)
    bottom = np.full(n, np.nan)
    target = np.full(n, np.nan)
    pfrom = np.full(n, np.nan)

    last_j1 = None  # (index, low) of the most recent swing low
    cur = None  # (neckline, bottom, target, from_index) of live pattern
    for i in range(n):
        if i in event_set:
            j2 = i
            if last_j1 is not None:
                j1, l1 = last_j1
                l2 = l[j2]
                if j2 - j1 >= min_sep_bars and abs(l2 - l1) / l1 <= low_tol:
                    peak = h[j1 + 1 : j2].max()
                    height = peak - min(l1, l2)
                    rejection = c[j2] > (h[j2] + l[j2]) / 2.0
                    if (
                        not np.isnan(atr[j2])
                        and height >= peak_mult * atr[j2]
                        and rejection
                    ):
                        cur = (peak, min(l1, l2), peak + height, j2)
            last_j1 = (j2, l[j2])
            if cur is not None and l[j2] < cur[1] * (1 - low_tol):
                cur = None  # new low broke the pattern bottom
        if cur is not None:
            neck[i], bottom[i], target[i], pfrom[i] = cur

    neck_s = pd.Series(neck, index=df.index)
    bottom_s = pd.Series(bottom, index=df.index)
    target_s = pd.Series(target, index=df.index)
    c_s = pd.Series(c, index=df.index)

    df["db_neckline"] = neck_s
    df["db_bottom"] = bottom_s
    df["db_target"] = target_s

    # Entry: first close above the neckline after the second
    # bottom confirms, while the pattern is fresh. NaN
    # neckline compares False, so no entry before a pattern.
    above = (c_s > neck_s).fillna(False)
    prev_above = above.shift(1).fillna(False)
    fresh = (~np.isnan(pfrom)) & (
        (np.arange(n) - np.where(np.isnan(pfrom), 0, pfrom)) <= fresh_bars
    )
    long_entry = (above & ~prev_above & fresh).fillna(False)

    # Exits: the pattern stop (close crosses below the
    # second-bottom low) and the projected target (close
    # above neckline + pattern height). Both require the
    # level to have been in force on the prior bar and are
    # blocked on an entry bar.
    in_force = (neck_s == neck_s.shift(1)).fillna(False)
    exit_below_bottom = (
        crossed_below(c_s, bottom_s).fillna(False) & in_force & ~long_entry
    )
    exit_above_target = (
        (c_s > target_s).fillna(False) & in_force & ~long_entry
    )
    long_exit = (exit_below_bottom | exit_above_target).astype(bool)

    df["long_entry"] = long_entry.astype(bool)
    df["short_entry"] = pd.Series(False, index=df.index)
    df["long_exit"] = long_exit
    df["short_exit"] = pd.Series(False, index=df.index)
    return df
