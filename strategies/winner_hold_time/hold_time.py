"""Hold-duration anatomy of the pooled dow+hammer book (batch 65).

Partitions the same closed trades by holding time. Gate
pre-registered in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_coin_split.coin_split import trade_metrics
from strategies.winner_hold_time import risk as R

__all__ = ["analyze", "summary_lines", "hold_hours", "bucket_of"]


def hold_hours(trades: pd.DataFrame) -> np.ndarray:
    return (trades["exit_t"].to_numpy(float)
            - trades["entry_t"].to_numpy(float)) / 3_600_000.0


def bucket_of(hours: float) -> str:
    for lo, hi, label in R.BUCKETS:
        if lo < hours <= hi or (lo == 0.0 and hours <= hi):
            return label
    return R.BUCKETS[-1][2]


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades) == 0:
        return {"buckets": {}, "gate": {"passes": False, "reason": "no trades"}}
    tr = trades.copy()
    tr["hold_h"] = hold_hours(tr)
    tr["bucket"] = [bucket_of(h) for h in tr["hold_h"]]
    buckets = {}
    for _, _, label in R.BUCKETS:
        sub = tr[tr["bucket"] == label]
        m = trade_metrics(sub)
        m["median_hold_h"] = float(sub["hold_h"].median()) if len(sub) else 0.0
        buckets[label] = m
    per_slug = {}
    for slug in R.UNDERLYINGS:
        sub = tr[tr["underlying"] == slug]
        per_slug[slug] = {
            "trades": int(len(sub)),
            "median_hold_h": float(sub["hold_h"].median()) if len(sub) else 0.0,
            "mean_hold_h": float(sub["hold_h"].mean()) if len(sub) else 0.0,
            "p90_hold_h": float(sub["hold_h"].quantile(0.9)) if len(sub) else 0.0,
        }
    median_hold = float(tr["hold_h"].median())
    positive = [label for label, m in buckets.items()
                if m["trades"] >= R.MIN_BUCKET_TRADES and m["net_pnl_usd"] > 0]
    pooled_net = float(tr["net_pnl"].sum())
    gate = {
        "median_hold_h": median_hold,
        "min_median_hold_h": R.GATE_MIN_MEDIAN_HOLD_H,
        "positive_buckets_20plus": positive,
        "min_positive_buckets": R.GATE_MIN_POSITIVE_BUCKETS,
        "passes": bool(median_hold >= R.GATE_MIN_MEDIAN_HOLD_H
                       and len(positive) >= R.GATE_MIN_POSITIVE_BUCKETS),
    }
    return {
        "pooled": trade_metrics(tr),
        "median_hold_h": median_hold,
        "mean_hold_h": float(tr["hold_h"].mean()),
        "p10_hold_h": float(tr["hold_h"].quantile(0.1)),
        "p90_hold_h": float(tr["hold_h"].quantile(0.9)),
        "share_net_le_24h": float(
            tr.loc[tr["hold_h"] <= 24, "net_pnl"].sum() / pooled_net)
        if pooled_net else 0.0,
        "buckets": buckets,
        "per_slug": per_slug,
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    lines = [f"hold median={a['median_hold_h']:.1f}h mean={a['mean_hold_h']:.1f}h "
             f"p10={a['p10_hold_h']:.1f}h p90={a['p90_hold_h']:.1f}h "
             f"net_share_<=24h={a['share_net_le_24h']:.1%}"]
    for label, m in a["buckets"].items():
        lines.append(f"BUCKET {label}: trades={m['trades']} "
                     f"net=${m['net_pnl_usd']:.2f} PF={m['profit_factor']:.2f} "
                     f"exp=${m['expectancy_usd']:.2f}")
    for slug, s in a["per_slug"].items():
        lines.append(f"SLUG {slug}: median_hold={s['median_hold_h']:.1f}h "
                     f"mean={s['mean_hold_h']:.1f}h p90={s['p90_hold_h']:.1f}h")
    return lines
