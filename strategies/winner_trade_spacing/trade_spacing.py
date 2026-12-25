"""Trade-entry spacing of the pooled winner book (batch 76).

Inter-arrival hours between pooled trade entries (sorted
entry_t; also per underlying): mean / median / CV (std/mean;
a Poisson arrival process has CV = 1), burstiness
B = (CV-1)/(CV+1) in [-1, 1], and the share of gaps under 1h
(simultaneous-ish entries across coins/underlyings) and over
7d (dead stretches). Clustered entries mean the book's trades
are not independent bets — effective sample size is smaller
than the trade count, compounding batch 71's PnL autocorrelation
(lag1 +0.38) — while long dead stretches question how often the
edge is actually on. Diagnostic only; gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_trade_spacing import risk as R

__all__ = ["analyze", "summary_lines", "spacing_stats", "gaps_hours"]

MS_PER_HOUR = 3_600_000.0


def gaps_hours(entry_t) -> np.ndarray:
    """Sorted inter-arrival gaps in hours from entry timestamps (ms)."""
    t = np.sort(np.asarray(entry_t, dtype=float))
    if len(t) < 2:
        return np.array([])
    return np.diff(t) / MS_PER_HOUR


def spacing_stats(entry_t) -> dict:
    g = gaps_hours(entry_t)
    n = int(len(g))
    if not n:
        return {"entries": int(len(np.asarray(entry_t))), "gaps": 0,
                "mean_hours": None, "median_hours": None,
                "std_hours": None, "cv": None, "burstiness": None,
                "min_hours": None, "max_hours": None,
                "share_gap_lt_1h": None, "share_gap_gt_7d": None}
    mean = float(g.mean())
    std = float(g.std(ddof=1)) if n > 1 else 0.0
    cv = (std / mean) if mean > 0 else None
    return {"entries": int(len(np.asarray(entry_t))), "gaps": n,
            "mean_hours": mean, "median_hours": float(np.median(g)),
            "std_hours": std, "cv": cv,
            "burstiness": ((cv - 1.0) / (cv + 1.0)) if cv is not None
            else None,
            "min_hours": float(g.min()), "max_hours": float(g.max()),
            "share_gap_lt_1h": float((g < R.BURST_GAP_HOURS).mean()),
            "share_gap_gt_7d": float((g > R.LONG_GAP_HOURS).mean())}


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    pooled = spacing_stats(trades["entry_t"].to_numpy(float)) if n \
        else spacing_stats(np.array([]))
    out = {"trades": n, "total_net_pnl_usd": float(x.sum()) if n else 0.0,
           "pooled": pooled, "by_underlying": {}, "by_coin": {}}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = spacing_stats(
                g["entry_t"].to_numpy(float))
    if n and "coin" in trades.columns:
        for coin, g in trades.groupby("coin", sort=True):
            out["by_coin"][str(coin)] = spacing_stats(
                g["entry_t"].to_numpy(float))
    cv = pooled["cv"]
    passes = bool(n >= R.GATE_MIN_TRADES and cv is not None
                  and cv <= R.GATE_MAX_CV)
    out["gate"] = {"pooled_cv": cv, "gate_max_cv": R.GATE_MAX_CV,
                   "burstiness": pooled["burstiness"],
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    elif cv is None:
        out["gate"]["reason"] = "CV undefined (zero mean gap)"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, b):
        if not b["gaps"]:
            return f"SPACING {name} entries={b['entries']} gaps=0"
        return (f"SPACING {name} entries={b['entries']} "
                f"mean={b['mean_hours']:.2f}h median={b['median_hours']:.2f}h "
                f"CV={b['cv']:.3f} B={b['burstiness']:.3f} "
                f"lt1h={b['share_gap_lt_1h']:.3f} "
                f"gt7d={b['share_gap_gt_7d']:.3f} "
                f"max={b['max_hours']:.1f}h")
    lines = [fmt("pooled", a["pooled"])]
    for slug in sorted(a["by_underlying"]):
        lines.append(fmt(slug, a["by_underlying"][slug]))
    for coin in sorted(a["by_coin"]):
        lines.append(fmt(coin, a["by_coin"][coin]))
    return lines
