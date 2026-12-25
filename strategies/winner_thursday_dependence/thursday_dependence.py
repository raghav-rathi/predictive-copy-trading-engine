"""Thursday dependence of the pooled winner book (batch 76).

Batch 49: ~75% of day_of_week_effect profit came from Thursday
shorts; batch 64: Thursday = 84.7% of dow net. This diagnostic
asks whether the pooled dow+hammer book survives removing every
trade entered on a Thursday (UTC), and what share of dow net
Thursday entries account for. Per-weekday (entry UTC weekday)
trade count / net / expectancy for dow alone and pooled, plus
the leave-Thursday-out pooled slice. Diagnostic only; gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_thursday_dependence import risk as R

__all__ = ["analyze", "summary_lines", "entry_weekdays", "slice_stats",
           "per_weekday"]


def entry_weekdays(trades: pd.DataFrame) -> np.ndarray:
    """Entry UTC weekday per trade, Mon=0 .. Sun=6."""
    if not len(trades):
        return np.array([], dtype=int)
    ts = pd.to_datetime(trades["entry_t"].to_numpy(dtype="int64"),
                        unit="ms", utc=True)
    return np.asarray(ts.dayofweek, dtype=int)


def slice_stats(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    wins = float(x[x > 0].sum()) if n else 0.0
    losses = float(-x[x < 0].sum()) if n else 0.0
    return {"trades": n,
            "net_pnl_usd": float(x.sum()) if n else 0.0,
            "expectancy_usd": float(x.mean()) if n else 0.0,
            "win_rate": float((x > 0).mean()) if n else 0.0,
            "profit_factor": (wins / losses) if losses > 0 else None}


def per_weekday(x: np.ndarray, weekdays: np.ndarray) -> dict:
    """Zero-filled per-weekday stats keyed by Mon..Sun."""
    x = np.asarray(x, dtype=float)
    weekdays = np.asarray(weekdays, dtype=int)
    return {R.WEEKDAY_NAMES[d]: slice_stats(x[weekdays == d])
            for d in range(7)}


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    wd = entry_weekdays(trades)
    if n and "underlying" in trades.columns:
        dow_mask = (trades["underlying"].to_numpy() == R.DOW_SLUG)
    else:
        dow_mask = np.zeros(n, dtype=bool)
    dow_x, dow_wd = x[dow_mask], wd[dow_mask]
    dow_net = float(dow_x.sum()) if len(dow_x) else 0.0
    thu_dow_net = float(dow_x[dow_wd == R.THURSDAY].sum()) \
        if len(dow_x) else 0.0
    # Share undefined (fail closed) when dow itself made no money.
    share = (thu_dow_net / dow_net) if dow_net > 0 else None
    ex_thu = slice_stats(x[wd != R.THURSDAY])
    passes = bool(n >= R.GATE_MIN_TRADES and share is not None
                  and ex_thu["net_pnl_usd"] > 0
                  and share <= R.GATE_MAX_THURSDAY_SHARE)
    out = {"trades": n,
           "total_net_pnl_usd": float(x.sum()) if n else 0.0,
           "pooled": slice_stats(x),
           "dow": slice_stats(dow_x),
           "per_weekday_pooled": per_weekday(x, wd),
           "per_weekday_dow": per_weekday(dow_x, dow_wd),
           "thursday_dow_net_usd": thu_dow_net,
           "thursday_share_of_dow_net": share,
           "leave_thursday_out_pooled": ex_thu,
           "leave_thursday_out_dow": slice_stats(dow_x[dow_wd != R.THURSDAY])}
    out["gate"] = {"leave_thursday_out_net_usd": ex_thu["net_pnl_usd"],
                   "thursday_share_of_dow_net": share,
                   "gate_max_thursday_share": R.GATE_MAX_THURSDAY_SHARE,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    elif share is None:
        out["gate"]["reason"] = "dow net <= 0, share undefined"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, b):
        pf = "None" if b["profit_factor"] is None \
            else f"{b['profit_factor']:.2f}"
        return (f"THU {name} n={b['trades']} net=${b['net_pnl_usd']:.2f} "
                f"exp=${b['expectancy_usd']:.2f} PF={pf} "
                f"win%={100 * b['win_rate']:.1f}")
    lines = [fmt("pooled", a["pooled"]), fmt("dow", a["dow"])]
    for name in R.WEEKDAY_NAMES:
        lines.append(fmt(f"dow {name}", a["per_weekday_dow"][name])
                     + " | " + fmt(f"pooled {name}",
                                   a["per_weekday_pooled"][name]))
    share = a["thursday_share_of_dow_net"]
    lines.append("THU thursday_share_of_dow_net="
                 + ("None" if share is None else f"{100 * share:.1f}%"))
    lines.append(fmt("leave-thursday-out pooled",
                     a["leave_thursday_out_pooled"]))
    lines.append(fmt("leave-thursday-out dow",
                     a["leave_thursday_out_dow"]))
    return lines
