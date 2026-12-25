"""Intramonth profile of pooled winner trades (batch 76).

Partitions pooled closed trades by UTC week-of-month of entry
(days 1-7, 8-14, 15-21, 22-28, 29-31) and by day-of-month
tercile (1-10, 11-20, 21-31), reporting net / expectancy /
trade count per bucket and the largest week's share of pooled
net. Calendar-concentration diagnostics so far covered weekday
(batch 71: weekend expectancy near zero), entry hour (batch 65:
00Z = 79% of net) and month; intramonth position is the
remaining calendar axis — a book whose net comes from one week
of the month (e.g. a monthly-expiry / turn-of-month effect) is
more fragile than the pooled print suggests. Diagnostic only;
gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_intramonth_profile import risk as R

__all__ = ["analyze", "summary_lines", "week_of_month",
           "tercile_of_month", "bucket_stats"]


def week_of_month(day: int) -> int:
    """1..5 for day-of-month 1..31 (29-31 form week 5)."""
    if not 1 <= int(day) <= 31:
        raise ValueError(f"day-of-month out of range: {day}")
    return min((int(day) - 1) // 7 + 1, 5)


def tercile_of_month(day: int) -> int:
    """0/1/2 for days 1-10 / 11-20 / 21-31."""
    if not 1 <= int(day) <= 31:
        raise ValueError(f"day-of-month out of range: {day}")
    return 0 if day <= 10 else (1 if day <= 20 else 2)


def _label(bucket) -> str:
    return f"{bucket[0]}-{bucket[1]}"


def bucket_stats(x: np.ndarray, total_net: float) -> dict:
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    net = float(x.sum()) if n else 0.0
    return {"trades": n, "net_pnl_usd": net,
            "expectancy_usd": float(x.mean()) if n else 0.0,
            "win_rate": float((x > 0).mean()) if n else 0.0,
            "share_of_net": (net / total_net) if total_net > 0 else None}


def _profile(days: np.ndarray, x: np.ndarray, buckets, fn) -> dict:
    total = float(x.sum()) if len(x) else 0.0
    idx = np.array([fn(int(d)) for d in days]) if len(days) else np.array([])
    out = {}
    for i, b in enumerate(buckets):
        key = i + 1 if fn is week_of_month else i
        out[_label(b)] = bucket_stats(x[idx == key], total)
    return out


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    total = float(x.sum()) if n else 0.0
    if n:
        days = pd.to_datetime(trades["entry_t"], unit="ms",
                              utc=True).dt.day.to_numpy()
    else:
        days = np.array([])
    by_week = _profile(days, x, R.WEEK_BUCKETS, week_of_month)
    by_tercile = _profile(days, x, R.TERCILE_BUCKETS, tercile_of_month)
    shares = [b["share_of_net"] for b in by_week.values()
              if b["share_of_net"] is not None]
    max_share = max(shares) if shares else None
    max_week = (max(by_week, key=lambda k: by_week[k]["share_of_net"])
                if shares else None)
    positive_weeks = int(sum(1 for b in by_week.values()
                             if b["net_pnl_usd"] > 0))
    out = {"trades": n, "total_net_pnl_usd": total,
           "by_week_of_month": by_week, "by_tercile": by_tercile,
           "max_week_share_of_net": max_share, "max_week": max_week,
           "positive_weeks": positive_weeks, "by_underlying": {}}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            gx = g["net_pnl"].to_numpy(float)
            gdays = pd.to_datetime(g["entry_t"], unit="ms",
                                   utc=True).dt.day.to_numpy()
            out["by_underlying"][str(slug)] = {
                "trades": int(len(g)), "net_pnl_usd": float(gx.sum()),
                "by_week_of_month": _profile(gdays, gx, R.WEEK_BUCKETS,
                                             week_of_month)}
    passes = bool(n >= R.GATE_MIN_TRADES and total > 0
                  and max_share is not None
                  and max_share <= R.GATE_MAX_WEEK_SHARE
                  and positive_weeks >= R.GATE_MIN_POSITIVE_WEEKS)
    out["gate"] = {"max_week_share_of_net": max_share,
                   "gate_max_week_share": R.GATE_MAX_WEEK_SHARE,
                   "positive_weeks": positive_weeks,
                   "gate_min_positive_weeks": R.GATE_MIN_POSITIVE_WEEKS,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    elif total <= 0:
        out["gate"]["reason"] = "pooled net not positive; share undefined"
    return out


def summary_lines(a: dict) -> list:
    lines = []
    for name, prof in (("week", a["by_week_of_month"]),
                       ("tercile", a["by_tercile"])):
        for label, b in prof.items():
            share = ("None" if b["share_of_net"] is None
                     else f"{b['share_of_net']:.3f}")
            lines.append(
                f"INTRAMONTH {name} {label} n={b['trades']} "
                f"net=${b['net_pnl_usd']:.2f} "
                f"exp=${b['expectancy_usd']:.2f} share={share}")
    ms = a["max_week_share_of_net"]
    lines.append(f"INTRAMONTH max_week={a['max_week']} "
                 f"max_share={'None' if ms is None else f'{ms:.3f}'} "
                 f"positive_weeks={a['positive_weeks']}/5")
    return lines
