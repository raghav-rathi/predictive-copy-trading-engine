"""Double top (M-pattern) signals: short only.

Thomas Bulkowski, Encyclopedia of Chart Patterns;
Investopedia, "Double Top". Rules:

    1. Swing highs: a bar j is a pivot high when its high
       is strictly greater than every high in the 5 bars
       before and the 5 bars after it (10-bar fractal).
       A pivot is only *confirmed* -- and only usable --
       on bar j+5, once all 5 following bars are known.
       The loop below therefore only ever reads pivots
       with index <= i-5 while processing bar i: no
       lookahead.
    2. Double top: two confirmed pivots whose highs are
       within 2% of each other, separated by >= 10 bars,
       with the pullback trough between them (lowest low
       from the first pivot to the second) at least
       1.5 x ATR deep below the higher top.
    3. Rejection at the second top: the second pivot bar
       must be a rejection candle -- upper shadow >= body,
       close in the lower half of its range, and upper
       shadow >= 0.25 x ATR (so the shadow is meaningful,
       not a rounding artifact).
    4. Entry: short_entry on the first bar after the
       pattern arms on which the close crosses below the
       neckline (the trough low). The pattern is consumed
       on entry (one short per pattern).
    5. Invalidation: if the close rises above the second
       top before the neckline breaks, or a later pivot
       prints more than 2% above the second top, the
       armed pattern is discarded.
    6. Exits: the pattern height (higher top minus
       neckline) projected down from the neckline is the
       target; short_exit fires on a close at/below the
       target (cross below) or on a close above the
       second top (invalidation). Both levels are frozen
       at entry and carried forward (columns
       `double_top_target`, `double_top_top`); an exit
       cannot fire on the entry bar itself.

Signal columns are boolean, no NaN. The detector is a
single deterministic pass over the bars; the truncation
test confirms signal values at bar j are identical
whether computed on the full frame or on the frame
truncated at j.
"""

import numpy as np
import pandas as pd

from strategies.base import crossed_above, crossed_below

PIVOT_HALF = 5          # fractal half-width; confirmation lag
TOP_TOL = 0.02          # tops within 2% of each other
MIN_SEP = 10            # bars between the two tops
TROUGH_DEPTH_ATR = 1.5  # trough >= 1.5 x ATR below the tops
REJ_SHADOW_ATR = 0.25   # rejection shadow >= 0.25 x ATR


def _pivot_highs(h: pd.Series, half: int = PIVOT_HALF) -> pd.Series:
    """Strict 2*half-bar fractal highs. pivot[j] is True when
    h[j] exceeds every high in [j-half, j-1] and [j+1,
    j+half]. Strictness means flat stretches produce no
    pivots. The series itself is computed with future bars;
    callers must only read pivot[j] at bars i >= j+half."""
    left = h.shift(1).rolling(half, min_periods=half).max()
    right = h.shift(-half).rolling(half, min_periods=half).max()
    return ((h > left) & (h > right)).fillna(False)


def add_signals(
    df: pd.DataFrame,
    top_tol: float = TOP_TOL,
    min_sep: int = MIN_SEP,
    trough_depth_atr: float = TROUGH_DEPTH_ATR,
) -> pd.DataFrame:
    df = df.copy()
    o = df["o"].to_numpy()
    h = df["h"].to_numpy()
    l = df["l"].to_numpy()
    c = df["c"].to_numpy()
    atr = df["atr14"].to_numpy()
    n = len(df)

    piv = _pivot_highs(df["h"]).to_numpy()

    short_entry = np.zeros(n, dtype=bool)
    target_at = np.full(n, np.nan)
    top_at = np.full(n, np.nan)

    pivots: list[int] = []  # confirmed pivot indices, ascending
    armed = None  # dict(top1, top2, neckline, target, pivot2_idx, armed_bar)

    for i in range(n):
        # A pivot at j = i - HALF is confirmed on bar i.
        if i >= PIVOT_HALF:
            j = i - PIVOT_HALF
            if piv[j]:
                # A materially higher high breaks any armed pattern.
                if armed is not None and h[j] > armed["top2"] * (1 + top_tol):
                    armed = None
                # Double top vs the previous confirmed pivot.
                if pivots:
                    p1 = pivots[-1]
                    top1, top2 = h[p1], h[j]
                    if (
                        j - p1 >= min_sep
                        and abs(top2 - top1) <= top_tol * top1
                    ):
                        trough = l[p1 : j + 1].min()
                        height = max(top1, top2) - trough
                        atr_i = atr[i]
                        if (
                            np.isfinite(atr_i)
                            and height >= trough_depth_atr * atr_i
                        ):
                            body = abs(c[j] - o[j])
                            upper_sh = h[j] - max(o[j], c[j])
                            mid = (h[j] + l[j]) / 2.0
                            rejection = (
                                upper_sh >= body
                                and c[j] <= mid
                                and upper_sh >= REJ_SHADOW_ATR * atr_i
                            )
                            if rejection:
                                armed = {
                                    "top1": top1,
                                    "top2": top2,
                                    "neckline": trough,
                                    "target": trough - height,
                                    "pivot2_idx": j,
                                    "armed_bar": i,
                                }
                pivots.append(j)

        if armed is not None:
            neckline = armed["neckline"]
            top2 = armed["top2"]
            if c[i] > top2:
                armed = None  # price exceeded the second top
            elif (
                i > armed["armed_bar"]
                and c[i] < neckline
                and i > 0
                and c[i - 1] >= neckline
            ):
                short_entry[i] = True
                target_at[i] = armed["target"]
                top_at[i] = top2
                armed = None  # pattern consumed

    target = pd.Series(target_at, index=df.index).ffill()
    top = pd.Series(top_at, index=df.index).ffill()
    df["double_top_target"] = target
    df["double_top_top"] = top

    level_unchanged = lambda s: s == s.shift(1)
    short_exit = (
        (crossed_below(df["c"], target) | crossed_above(df["c"], top))
        & ~pd.Series(short_entry, index=df.index)
        & level_unchanged(target)
        & level_unchanged(top)
    ).fillna(False)

    df["long_entry"] = pd.Series(False, index=df.index)
    df["short_entry"] = pd.Series(short_entry, index=df.index)
    df["long_exit"] = pd.Series(False, index=df.index)
    df["short_exit"] = short_exit.astype(bool)
    return df
