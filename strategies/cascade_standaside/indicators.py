"""Cascade detection indicators (stand-aside overlay).

A liquidation cascade bar is a 1h bar where forced selling/buying
blows out range and volume together. Definition, FIXED A PRIORI
(no PnL tuning — see CALIBRATION.md):

    cascade  =  (h - l) > 3 x ATR(14)
            AND v > 2 x trailing-20-bar median volume
            AND |c - o| > 1.5 x ATR(14)

    cascade_dir = sign(c - o)   (+1 up-cascade, -1 down-cascade)

    stand_aside = True on the cascade bar and the 5 bars after
                  it (signal bars), so executions are suppressed
                  on the 6 bars after a cascade bar — see
                  add_indicators for the harness reasoning.

Per-bar columns:

    atr14        -- Wilder ATR(14) (risk / cascade scale)
    vol_med20    -- trailing-20-bar median volume
    cascade      -- bool, this bar is a cascade bar
    cascade_dir  -- +1 / -1 on cascade bars, 0 otherwise
    stand_aside  -- bool, a cascade fired on this bar or within
                  the previous 5 bars (signal bars). The harness
                  executes a signal from bar i at bar i+1's open,
                  so vetoing signals on bars i..i+5 suppresses
                  executions on the 6 bars after the cascade bar.

No lookahead: ATR, the volume median and the cascade test use
only data through bar i; stand_aside on bar i uses cascades on
bars i-5 .. i only.
"""

import numpy as np
import pandas as pd

from strategies import base as B

ATR_N = 14
RANGE_ATR_MULT = 3.0
VOLUME_MEDIAN_N = 20
VOLUME_MEDIAN_MULT = 2.0
BODY_ATR_MULT = 1.5
STAND_ASIDE_BARS = 6


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    atr = B.atr(df["h"], df["l"], df["c"], ATR_N)
    df["atr14"] = atr
    vol_med = df["v"].rolling(VOLUME_MEDIAN_N, min_periods=VOLUME_MEDIAN_N).median()
    df["vol_med20"] = vol_med

    bar_range = df["h"] - df["l"]
    body = (df["c"] - df["o"]).abs()
    cascade = (
        (bar_range > RANGE_ATR_MULT * atr)
        & (df["v"] > VOLUME_MEDIAN_MULT * vol_med)
        & (body > BODY_ATR_MULT * atr)
    ).fillna(False)
    df["cascade"] = cascade.astype(bool)
    df["cascade_dir"] = np.where(
        cascade, np.sign(df["c"] - df["o"]).astype(int), 0
    ).astype(int)

    # Stand aside on the cascade bar and the 5 bars after it
    # (signal bars). The harness executes a signal from bar i at
    # bar i+1's open, so this vetoes executions on the 6 bars
    # after the cascade bar — exactly the stand-aside window.
    df["stand_aside"] = (
        cascade.astype(int).rolling(STAND_ASIDE_BARS, min_periods=1).sum() > 0
    ).astype(bool)
    return df


def cascade_counts(df: pd.DataFrame) -> dict:
    """Per-frame cascade tallies (for BACKTEST.md reporting)."""
    casc = df[df["cascade"]]
    return {
        "n_cascade": int(len(casc)),
        "n_up": int((casc["cascade_dir"] == 1).sum()),
        "n_down": int((casc["cascade_dir"] == -1).sum()),
        "n_stand_aside_bars": int(df["stand_aside"].sum()),
        "bars": int(len(df)),
    }


def continuation_rate(df: pd.DataFrame, horizon: int = STAND_ASIDE_BARS) -> dict:
    """Post-cascade continuation check.

    Fraction of cascade bars where the close ``horizon`` bars later
    is further in the cascade direction than the cascade bar's own
    close. This is the measured counterpart of the ledger review's
    "~44% continuation" claim (research review finding #6) — the
    number is reported as measured, agreement is not forced.
    """
    casc = df[df["cascade"]]
    n = len(casc)
    if n == 0:
        return {"n_cascade": 0, "n_continued": 0, "rate": float("nan")}
    idx = casc.index.to_numpy()
    # Positional lookup: index is a default RangeIndex after load, but
    # be safe and map label -> position.
    pos = {label: k for k, label in enumerate(df.index)}
    continued = 0
    for label, direction in zip(idx, casc["cascade_dir"].to_numpy()):
        k = pos[label]
        j = k + horizon
        if j >= len(df):
            continue
        c0 = df["c"].iloc[k]
        c1 = df["c"].iloc[j]
        if direction > 0 and c1 > c0:
            continued += 1
        elif direction < 0 and c1 < c0:
            continued += 1
    n_scored = sum(1 for label in idx if pos[label] + horizon < len(df))
    return {
        "n_cascade": int(n),
        "n_scored": int(n_scored),
        "n_continued": int(continued),
        "rate": (continued / n_scored) if n_scored else float("nan"),
    }
