"""Adverse-selection measurement: 6-bar post-entry markouts.

For every raw entry signal of an underlying (no overlay applied),
measure what the trade WOULD have done over the next 6 bars if it
had been taken at the price the harness fills at:

    entry price  = open of the signal bar + 1 (harness convention)
    markout      = close 6 bars after the entry bar, signed by side
                   (long: (c - entry)/entry; short: (entry - c)/entry)
                   in basis points

Each signal is classified three ways:

    post_cascade -- a cascade fired on the signal bar or within
                    the 5 bars before it (the batch-57 blanket
                    6-bar veto window: ``stand_aside`` on the
                    signal bar). These are the entries the blanket
                    rule stood aside from.
    toxic        -- directionally against the entry: a LONG signal
                    with a DOWN cascade in the last 3 signal bars,
                    or a SHORT signal with an UP cascade in the
                    last 3 (``stand_aside_dir_long`` /
                    ``stand_aside_dir_short`` on the signal bar).
                    These are the entries the refined dir3 rule
                    stands aside from.
    aligned      -- a cascade in the ENTRY's own direction within
                    the last 3 signal bars (long after an up
                    cascade / short after a down cascade). The
                    refined rule leaves these alone; the blanket
                    rule vetoes them too.

``entry_markouts(df)`` returns one row per scorable signal
(signals too close to the end of the frame to score are dropped).
``summarise(rows)`` aggregates to the mean markout (bp/trade) and
counts per class. A negative mean markout on the vetoed class is
the adverse selection standing aside avoids: each avoided trade
saves ~|mean| bp of 6-bar drift on average.

This is a SIGNAL-level measurement (every signal is scored whether
or not the backtest would have been flat to take it), so it is
independent of the harness's one-position-at-a-time state. No
lookahead: the markout uses closes after the signal bar, which is
the point — it is an out-of-sample-style measurement of what the
signal's next 6 bars did.
"""

import numpy as np
import pandas as pd

MARKOUT_BARS = 6


def entry_markouts(df: pd.DataFrame) -> pd.DataFrame:
    """One row per scorable raw entry signal with its 6-bar markout."""
    n = len(df)
    o = df["o"].to_numpy()
    c = df["c"].to_numpy()
    le = df["long_entry"].fillna(False).to_numpy(bool)
    se = df["short_entry"].fillna(False).to_numpy(bool)
    post = df["stand_aside"].fillna(False).to_numpy(bool) if "stand_aside" in df.columns else np.zeros(n, dtype=bool)
    toxic_long = df["stand_aside_dir_long"].fillna(False).to_numpy(bool) if "stand_aside_dir_long" in df.columns else np.zeros(n, dtype=bool)
    toxic_short = df["stand_aside_dir_short"].fillna(False).to_numpy(bool) if "stand_aside_dir_short" in df.columns else np.zeros(n, dtype=bool)

    rows = []
    for i in range(n):
        side = None
        if le[i]:
            side = "long"
        elif se[i]:
            side = "short"
        if side is None:
            continue
        entry_bar = i + 1
        exit_bar = entry_bar + MARKOUT_BARS
        if exit_bar >= n:
            continue
        entry_px = o[entry_bar]
        if entry_px <= 0:
            continue
        close_px = c[exit_bar]
        if side == "long":
            markout_bp = (close_px - entry_px) / entry_px * 10_000
            toxic = bool(toxic_long[i])
        else:
            markout_bp = (entry_px - close_px) / entry_px * 10_000
            toxic = bool(toxic_short[i])
        # "aligned" is computed vectorised below, from cascade_dir.
        rows.append(
            {
                "signal_bar": int(i),
                "side": side,
                "entry_px": float(entry_px),
                "markout_bp": float(markout_bp),
                "post_cascade": bool(post[i]),
                "toxic": bool(toxic),
                "aligned": False,
            }
        )
    out = pd.DataFrame(rows)
    if len(out) == 0:
        out["aligned"] = pd.Series(dtype=bool)
        return out
    # Recompute "aligned" vectorised from the frame: long + up-cascade
    # in last 3 bars, or short + down-cascade in last 3 bars.
    up3 = (df["cascade_dir"] == 1).astype(int).rolling(3, min_periods=1).sum().to_numpy() > 0
    dn3 = (df["cascade_dir"] == -1).astype(int).rolling(3, min_periods=1).sum().to_numpy() > 0
    idx = out["signal_bar"].to_numpy()
    sides = out["side"].to_numpy()
    out["aligned"] = np.where(
        sides == "long", up3[idx], dn3[idx]
    ).astype(bool)
    return out


def summarise(rows: pd.DataFrame) -> dict:
    """Mean 6-bar markout (bp/trade) and counts per signal class."""
    if len(rows) == 0:
        return {
            "n_signals": 0,
            "n_post_cascade": 0,
            "mean_markout_bp_all": float("nan"),
            "mean_markout_bp_post_cascade": float("nan"),
            "mean_markout_bp_not_post_cascade": float("nan"),
            "n_toxic": 0,
            "mean_markout_bp_toxic": float("nan"),
            "n_aligned": 0,
            "mean_markout_bp_aligned": float("nan"),
        }
    post = rows[rows["post_cascade"]]
    not_post = rows[~rows["post_cascade"]]
    toxic = rows[rows["toxic"]]
    aligned = rows[rows["aligned"] & ~rows["toxic"]]
    return {
        "n_signals": int(len(rows)),
        "n_post_cascade": int(len(post)),
        "mean_markout_bp_all": float(rows["markout_bp"].mean()),
        "mean_markout_bp_post_cascade": float(post["markout_bp"].mean()) if len(post) else float("nan"),
        "mean_markout_bp_not_post_cascade": float(not_post["markout_bp"].mean()) if len(not_post) else float("nan"),
        "n_toxic": int(len(toxic)),
        "mean_markout_bp_toxic": float(toxic["markout_bp"].mean()) if len(toxic) else float("nan"),
        "n_aligned": int(len(aligned)),
        "mean_markout_bp_aligned": float(aligned["markout_bp"].mean()) if len(aligned) else float("nan"),
    }
