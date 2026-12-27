"""Effective bets via entry clustering (batch 78).

Sort pooled trades by entry_t; single-linkage chain-cluster
entries where each successive entry is within 6h of the previous
entry. Report cluster count, trades/cluster distribution, share
of net from the largest cluster, effective bets =
1/sum((cluster_net_share)^2) using absolute net shares, and
cluster-level win rate/expectancy. Sensitivities at 1h/24h.
Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_effective_bets import risk as R

__all__ = ["analyze", "summary_lines", "cluster_trades",
           "cluster_stats"]

HOUR_MS = 3_600_000


def cluster_trades(trades: pd.DataFrame,
                   linkage_hours: float = R.LINKAGE_HOURS) -> list:
    """List of clusters (each a list of row indices into the
    entry-sorted frame) under single-linkage chaining."""
    if not len(trades):
        return []
    order = np.argsort(trades["entry_t"].to_numpy(np.int64),
                       kind="stable")
    entry = trades["entry_t"].to_numpy(np.int64)[order]
    gap = linkage_hours * HOUR_MS
    clusters, cur = [], [int(order[0])]
    for i in range(1, len(entry)):
        if entry[i] - entry[i - 1] <= gap:
            cur.append(int(order[i]))
        else:
            clusters.append(cur)
            cur = [int(order[i])]
    clusters.append(cur)
    return clusters


def cluster_stats(trades: pd.DataFrame,
                  linkage_hours: float = R.LINKAGE_HOURS) -> dict:
    n = int(len(trades))
    clusters = cluster_trades(trades, linkage_hours)
    pnl = trades["net_pnl"].to_numpy(float) if n else np.array([])
    sizes = np.array([len(c) for c in clusters], dtype=float)
    nets = np.array([float(pnl[c].sum()) for c in clusters])
    pooled_net = float(pnl.sum()) if n else 0.0
    hist = {}
    for s in sizes:
        hist[str(int(s))] = hist.get(str(int(s)), 0) + 1
    abs_total = float(np.abs(nets).sum()) if len(nets) else 0.0
    shares = np.abs(nets) / abs_total if abs_total > 0 else nets * 0
    eff = float(1.0 / (shares ** 2).sum()) if abs_total > 0 else None
    largest = None
    if len(nets):
        li = int(np.argmax(np.abs(nets)))
        largest = {
            "trades": int(sizes[li]), "net_usd": float(nets[li]),
            "abs_net_share": float(shares[li]),
            "signed_share_of_pooled_net": (
                float(nets[li] / pooled_net) if pooled_net != 0
                else None)}
    return {
        "linkage_hours": linkage_hours,
        "trades": n, "clusters": int(len(clusters)),
        "cluster_share_of_trades": (len(clusters) / n if n else None),
        "pooled_net_usd": pooled_net,
        "trades_per_cluster": {
            "mean": float(sizes.mean()) if len(sizes) else 0.0,
            "median": float(np.median(sizes)) if len(sizes) else 0.0,
            "max": int(sizes.max()) if len(sizes) else 0,
            "singletons": int((sizes == 1).sum()),
            "singleton_share": (float((sizes == 1).mean())
                                if len(sizes) else None),
            "histogram_size_to_clusters": dict(
                sorted(hist.items(), key=lambda kv: int(kv[0])))},
        "largest_cluster_by_abs_net": largest,
        "max_trades_cluster": int(sizes.max()) if len(sizes) else 0,
        "effective_bets": eff,
        "cluster_win_rate": (float((nets > 0).mean())
                             if len(nets) else None),
        "cluster_expectancy_usd": (float(nets.mean())
                                   if len(nets) else None),
        "cluster_net_sd_usd": (float(nets.std(ddof=1))
                               if len(nets) > 1 else 0.0),
    }


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    head = cluster_stats(trades, R.LINKAGE_HOURS)
    sens = {f"{h:g}h": cluster_stats(trades, h)
            for h in R.SENSITIVITY_LINKAGE_HOURS}
    passes = bool(n >= R.GATE_MIN_TRADES
                  and head["cluster_share_of_trades"] is not None
                  and head["cluster_share_of_trades"]
                  >= R.GATE_MIN_CLUSTER_SHARE)
    out = {"trades": n, "headline_6h": head, "sensitivity": sens,
           "gate": {"clusters": head["clusters"], "trades": n,
                    "cluster_share_of_trades":
                        head["cluster_share_of_trades"],
                    "min_cluster_share": R.GATE_MIN_CLUSTER_SHARE,
                    "min_trades": R.GATE_MIN_TRADES,
                    "passes": passes}}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def _line(label: str, s: dict) -> str:
    tpc, lg = s["trades_per_cluster"], s["largest_cluster_by_abs_net"]
    return (f"{label}: clusters={s['clusters']}/{s['trades']} "
            f"({100 * (s['cluster_share_of_trades'] or 0):.1f}%) "
            f"trades/cluster mean={tpc['mean']:.2f} "
            f"median={tpc['median']:.0f} max={tpc['max']} "
            f"singletons={tpc['singletons']} "
            f"effective_bets={s['effective_bets'] if s['effective_bets'] is None else round(s['effective_bets'], 2)} "
            f"cluster_win%={100 * (s['cluster_win_rate'] or 0):.1f} "
            f"cluster_exp=${s['cluster_expectancy_usd'] or 0:.2f} "
            f"largest_net=${lg['net_usd']:.2f} "
            f"({lg['trades']} trades, "
            f"{100 * (lg['signed_share_of_pooled_net'] or 0):.1f}% "
            f"of pooled net)" if lg else f"{label}: no clusters")


def summary_lines(a: dict) -> list:
    lines = [f"EFFECTIVE_BETS pooled_net="
             f"${a['headline_6h']['pooled_net_usd']:.2f}",
             "  " + _line("6h", a["headline_6h"])]
    for k in sorted(a["sensitivity"], key=lambda x: float(x[:-1])):
        lines.append("  " + _line(k, a["sensitivity"][k]))
    return lines
