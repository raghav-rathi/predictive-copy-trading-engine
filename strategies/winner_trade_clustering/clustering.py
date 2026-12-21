"""Temporal clustering of pooled winner closed trades (batch 72).

Exit-time order. Inter-exit gap distribution, trades per active
UTC day, top-decile-by-count days' share of net PnL, and a
burstiness coefficient B = (std - mean) / (std + mean) of daily
counts. Diagnostic only. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math
from collections import Counter
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from strategies.winner_trade_clustering import risk as R

__all__ = ["analyze", "summary_lines", "burstiness", "gap_stats",
           "daily_stats"]

HOUR_MS = 3_600_000
DAY_MS = 86_400_000


def burstiness(counts) -> float:
    """B = (std - mean) / (std + mean); population std.

    B = -1 for perfectly regular counts, ~0 for Poisson-like
    (std ~ mean), -> +1 for extreme bursts. 0.0 if undefined.
    """
    c = np.asarray(counts, dtype=float)
    if len(c) == 0:
        return 0.0
    mean, std = float(c.mean()), float(c.std(ddof=0))
    if mean + std == 0:
        return 0.0
    return (std - mean) / (std + mean)


def gap_stats(exit_t_ms) -> dict:
    """Inter-exit gaps (hours) between successive exits."""
    t = np.sort(np.asarray(exit_t_ms, dtype=float))
    gaps = np.diff(t) / HOUR_MS if len(t) > 1 else np.array([])
    out = {"gaps": int(len(gaps)),
           "median_hours": float(np.median(gaps)) if len(gaps) else 0.0,
           "p90_hours": float(np.percentile(gaps, 90)) if len(gaps) else 0.0,
           "mean_hours": float(gaps.mean()) if len(gaps) else 0.0,
           "min_hours": float(gaps.min()) if len(gaps) else 0.0,
           "max_hours": float(gaps.max()) if len(gaps) else 0.0}
    for h in R.GAP_HOURS:
        out[f"share_within_{int(h)}h"] = (
            float((gaps <= h).mean()) if len(gaps) else 0.0)
    return out


def _day_label(day_index: int) -> str:
    return datetime.fromtimestamp(day_index * DAY_MS / 1000.0,
                                  tz=timezone.utc).strftime("%Y-%m-%d")


def daily_stats(exit_t_ms, net_pnl) -> dict:
    """Per-UTC-day (exit date) counts, PnL, burstiness, top decile."""
    t = np.asarray(exit_t_ms, dtype=np.int64)
    pnl = np.asarray(net_pnl, dtype=float)
    total = float(pnl.sum()) if len(pnl) else 0.0
    if len(t) == 0:
        return {"active_days": 0, "calendar_days": 0,
                "active_day_share": 0.0, "total_net_pnl_usd": 0.0,
                "trades_per_active_day": {}, "count_histogram": {},
                "burstiness_calendar_days": 0.0,
                "burstiness_active_days": 0.0, "top_decile_days": {}}
    day = t // DAY_MS
    counts, pnls = {}, {}
    for d, p in zip(day.tolist(), pnl.tolist()):
        counts[d] = counts.get(d, 0) + 1
        pnls[d] = pnls.get(d, 0.0) + p
    active = np.array(sorted(counts.values()), dtype=float)
    first, last = min(counts), max(counts)
    calendar = np.array([counts.get(d, 0)
                         for d in range(first, last + 1)], dtype=float)
    # Top decile of active days by count; ties -> earlier date first.
    ranked = sorted(counts, key=lambda d: (-counts[d], d))
    k = max(1, int(math.ceil(R.TOP_DAY_FRACTION * len(ranked))))
    top = ranked[:k]
    top_pnl = float(sum(pnls[d] for d in top))
    top_trades = int(sum(counts[d] for d in top))
    hist = Counter(int(c) for c in active)
    return {
        "active_days": int(len(counts)),
        "calendar_days": int(len(calendar)),
        "active_day_share": float(len(counts) / len(calendar)),
        "total_net_pnl_usd": total,
        "trades_per_active_day": {
            "mean": float(active.mean()),
            "median": float(np.median(active)),
            "p90": float(np.percentile(active, 90)),
            "max": int(active.max()),
        },
        "count_histogram": {str(c): int(hist[c]) for c in sorted(hist)},
        "burstiness_calendar_days": burstiness(calendar),
        "burstiness_active_days": burstiness(active),
        "top_decile_days": {
            "days": k,
            "min_trades_on_day": int(min(counts[d] for d in top)),
            "trades": top_trades,
            "share_of_trades": top_trades / len(t),
            "net_pnl_usd": top_pnl,
            "share_of_net_pnl": top_pnl / total if total else 0.0,
            "dates": [_day_label(d) for d in sorted(top)],
        },
    }


def _series_stats(trades: pd.DataFrame) -> dict:
    if len(trades) == 0:
        return {"trades": 0, "gaps": gap_stats([]),
                "daily": daily_stats([], [])}
    return {"trades": int(len(trades)),
            "gaps": gap_stats(trades["exit_t"].to_numpy()),
            "daily": daily_stats(trades["exit_t"].to_numpy(),
                                 trades["net_pnl"].to_numpy(float))}


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades):
        cols = [c for c in ("exit_t", "entry_t", "underlying", "coin")
                if c in trades.columns]
        t = trades.sort_values(cols).reset_index(drop=True) if cols else trades
    else:
        t = trades
    pooled = _series_stats(t)
    out = {"trades": int(len(t)),
           "total_net_pnl_usd": pooled["daily"]["total_net_pnl_usd"],
           "pooled": pooled, "by_underlying": {}}
    if len(t) and "underlying" in t.columns:
        for slug, g in t.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = _series_stats(g)
    share = pooled["daily"]["top_decile_days"].get("share_of_net_pnl", 0.0)
    passes = bool(len(t) >= R.GATE_MIN_TRADES
                  and out["total_net_pnl_usd"] > 0
                  and share < R.GATE_MAX_TOP_DECILE_NET_SHARE)
    out["gate"] = {"top_decile_share_of_net_pnl": share,
                   "gate_max_share": R.GATE_MAX_TOP_DECILE_NET_SHARE,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if len(t) < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    elif out["total_net_pnl_usd"] <= 0:
        out["gate"]["reason"] = "total net PnL <= 0; share undefined"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, s):
        g, d = s["gaps"], s["daily"]
        td = d["top_decile_days"]
        tpd = d["trades_per_active_day"]
        return (f"CLUSTER {name} n={s['trades']} "
                f"gapMed={g['median_hours']:.1f}h gapP90={g['p90_hours']:.1f}h "
                f"within1/6/24h={100 * g['share_within_1h']:.0f}/"
                f"{100 * g['share_within_6h']:.0f}/"
                f"{100 * g['share_within_24h']:.0f}% "
                f"activeDays={d['active_days']}/{d['calendar_days']} "
                f"trades/day mean={tpd.get('mean', 0):.2f} "
                f"max={tpd.get('max', 0)} "
                f"burst={d['burstiness_calendar_days']:+.3f} "
                f"topDecileDays={td.get('days', 0)} "
                f"shareNet={100 * td.get('share_of_net_pnl', 0):.1f}% "
                f"shareTrades={100 * td.get('share_of_trades', 0):.1f}%")
    lines = [fmt("pooled", a["pooled"])]
    for slug, s in sorted(a["by_underlying"].items()):
        lines.append(fmt(slug, s))
    return lines
