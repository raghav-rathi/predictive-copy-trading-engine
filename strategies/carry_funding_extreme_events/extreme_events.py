"""Extreme funding hours and post-extreme persistence (batch 76).

Basket-mean hourly funding beyond +/-0.01%/h: count, same-sign
clustering within +/-24h, and mean basket APR over the next
24h/72h (extreme hour excluded) vs the unconditional APR. Gate:
72h-after-positive-extreme APR retains >= 50% of the mean
extreme-hour APR. Funding-income diagnostic only; spot leg/drag
not modelled. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_extreme_events import risk as R
from strategies.carry_funding_extreme_events.funding_loader import load_aligned

__all__ = ["apr_pct", "extreme_indices", "cluster_share",
           "forward_apr", "sign_stats", "run_audit", "summary_lines"]


def apr_pct(mean_hourly_rate):
    """Annualise a mean hourly funding rate to APR percent."""
    return float(mean_hourly_rate) * R.HOURS_PER_YEAR * 100.0


def extreme_indices(basket_rate, sign, threshold=R.EXTREME_RATE):
    """Indices of strict extremes: sign=+1 rate>thr, sign=-1 rate<-thr."""
    x = np.asarray(basket_rate, dtype=float)
    if sign > 0:
        return np.flatnonzero(x > threshold)
    return np.flatnonzero(x < -threshold)


def cluster_share(t_ms, idx, cluster_hours=R.CLUSTER_HOURS):
    """Share of extremes with another (same-sign) extreme within
    +/-cluster_hours. None when there are no extremes."""
    if len(idx) == 0:
        return None
    if len(idx) == 1:
        return 0.0
    t = np.asarray(t_ms, dtype=np.int64)[np.asarray(idx)]
    window = cluster_hours * R.HOUR_MS
    gaps = np.diff(t)  # idx ascending, so t ascending
    near = np.zeros(len(t), dtype=bool)
    near[:-1] |= gaps <= window
    near[1:] |= gaps <= window
    return float(near.mean())


def forward_apr(basket_rate, idx, horizon):
    """(mean APR%, median APR%, n_used, n_excluded) over hours
    i+1..i+horizon after each extreme; events without a full
    forward window are excluded and counted."""
    x = np.asarray(basket_rate, dtype=float)
    vals, excluded = [], 0
    for i in idx:
        if i + 1 + horizon <= len(x):
            vals.append(apr_pct(x[i + 1:i + 1 + horizon].mean()))
        else:
            excluded += 1
    if not vals:
        return None, None, 0, excluded
    return float(np.mean(vals)), float(np.median(vals)), len(vals), excluded


def sign_stats(t_ms, basket_rate, sign):
    """Extreme-event statistics for one sign (+1 / -1)."""
    x = np.asarray(basket_rate, dtype=float)
    idx = extreme_indices(x, sign)
    stats = {"count": int(len(idx)),
             "share_of_hours": float(len(idx) / len(x)) if len(x) else None,
             "cluster_share_24h": cluster_share(t_ms, idx),
             "extreme_hour_apr_pct":
                 apr_pct(x[idx].mean()) if len(idx) else None,
             "extreme_hour_rate_mean":
                 float(x[idx].mean()) if len(idx) else None}
    for horizon in R.FORWARD_HOURS:
        mean_apr, med_apr, used, excluded = forward_apr(x, idx, horizon)
        stats[f"forward_{horizon}h_apr_pct"] = mean_apr
        stats[f"forward_{horizon}h_apr_median_pct"] = med_apr
        stats[f"forward_{horizon}h_n"] = used
        stats[f"forward_{horizon}h_excluded"] = excluded
        base = stats["extreme_hour_apr_pct"]
        stats[f"retention_{horizon}h"] = (
            float(mean_apr / base)
            if mean_apr is not None and base not in (None, 0.0) else None)
    return stats


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    basket_rate = rates.mean(axis=1)
    pos = sign_stats(t, basket_rate, +1)
    neg = sign_stats(t, basket_rate, -1)
    retention = pos["retention_72h"]
    passes = bool(retention is not None
                  and retention >= R.GATE_MIN_RETENTION_72H)
    gate = {"retention_72h": retention,
            "min_retention_72h": R.GATE_MIN_RETENTION_72H,
            "positive_extremes": pos["count"],
            "hours": int(len(t)), "passes": passes}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "hours": int(len(t)),
            "extreme_rate": R.EXTREME_RATE,
            "positive": pos,
            "negative": neg,
            "basket_rate_max": float(basket_rate.max()),
            "basket_rate_min": float(basket_rate.min()),
            "unconditional_apr_pct": apr_pct(basket_rate.mean()),
            "basket_apr_pct": apr_pct(basket_rate.mean()),
            "basket_net_income_usd":
                float(basket_rate.sum() * R.NOTIONAL_USD * len(R.COINS)),
            "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    lines = []
    for label, s in (("POS", res["positive"]), ("NEG", res["negative"])):
        def f(v, fmt="{:.2f}"):
            return "n/a" if v is None else fmt.format(v)
        lines.append(
            f"{label} count={s['count']} "
            f"share={f(s['share_of_hours'], '{:.2%}')} "
            f"cluster24h={f(s['cluster_share_24h'], '{:.1%}')} "
            f"extremeAPR={f(s['extreme_hour_apr_pct'])}% "
            f"fwd24hAPR={f(s['forward_24h_apr_pct'])}% "
            f"(n={s['forward_24h_n']}) "
            f"fwd72hAPR={f(s['forward_72h_apr_pct'])}% "
            f"(n={s['forward_72h_n']}) "
            f"retention72h={f(s['retention_72h'], '{:.3f}')}")
    lines.append(
        f"EXTREMES unconditionalAPR={res['unconditional_apr_pct']:.2f}% "
        f"basketAPR={res['basket_apr_pct']:.2f}%")
    return lines
