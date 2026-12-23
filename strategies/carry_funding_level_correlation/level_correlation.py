"""Cross-coin funding-level correlations for carry (batch 74).

Always-on delta-neutral carry (long spot / short perp) collects
hourly funding when positive, pays when negative. This unit
asks whether the three coins' funding LEVELS move together —
one factor in three wrappers — or diversify: pairwise Pearson
and Spearman correlations of hourly levels on common
timestamps, the same on daily-mean funding (complete UTC
days), and per-coin mean APR for context. Funding-income
diagnostic only; spot leg/drag not modelled.
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

from itertools import combinations

import numpy as np

from strategies.carry_funding_level_correlation import risk as R
from strategies.carry_funding_level_correlation.funding_loader import (
    load_aligned)

__all__ = ["pearson", "spearman", "rankdata", "daily_means",
           "pairwise_correlations", "run_audit", "summary_lines"]

DAY_MS = 86_400_000


def pearson(x, y):
    """Pearson correlation; None if either side is constant."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) < 2 or x.std() == 0.0 or y.std() == 0.0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def rankdata(x):
    """Average ranks (1-based), ties averaged. No scipy needed."""
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x), dtype=float)
    sx = x[order]
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and sx[j + 1] == sx[i]:
            j += 1
        ranks[order[i:j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    return ranks


def spearman(x, y):
    """Spearman rank correlation; None if either side constant."""
    return pearson(rankdata(x), rankdata(y))


def daily_means(t_ms, rates):
    """(complete-day count, daily-mean matrix[n_days, n_coins]).

    A UTC day counts only with 24 aligned hourly rows; partial
    edge days are excluded, never averaged in.
    """
    r = np.asarray(rates, dtype=float)
    if r.ndim == 1:
        r = r[:, None]
    days = np.asarray(t_ms, dtype=np.int64) // DAY_MS
    rows = [r[days == d].mean(axis=0) for d in sorted(set(days.tolist()))
            if (days == d).sum() == 24]
    if not rows:
        return 0, np.empty((0, r.shape[1]))
    return len(rows), np.vstack(rows)


def pairwise_correlations(coins, matrix):
    """{"BTC-ETH": {pearson, spearman, n}, ...} for all pairs."""
    m = np.asarray(matrix, dtype=float)
    out = {}
    for i, j in combinations(range(len(coins)), 2):
        out[f"{coins[i]}-{coins[j]}"] = {
            "pearson": pearson(m[:, i], m[:, j]),
            "spearman": spearman(m[:, i], m[:, j]),
            "n": int(len(m)),
        }
    return out


def _mean_defined(values):
    vals = [v for v in values if v is not None]
    return float(np.mean(vals)) if vals else None


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    hourly = pairwise_correlations(R.COINS, rates)
    n_days, daily = daily_means(t, rates)
    daily_corr = pairwise_correlations(R.COINS, daily)
    per_coin = {}
    for i, coin in enumerate(R.COINS):
        col = rates[:, i]
        per_coin[coin] = {
            "label": coin,
            "hours": int(len(col)),
            "mean_hourly_rate": float(col.mean()) if len(col) else 0.0,
            "apr_pct": float(col.mean() * R.HOURS_PER_YEAR * 100.0)
                       if len(col) else 0.0,
            "hourly_std": float(col.std(ddof=1)) if len(col) > 1 else 0.0,
            "net_income_usd": float(col.sum() * R.NOTIONAL_USD),
            "positive_hour_share": float((col > 0).mean())
                                   if len(col) else 0.0,
        }
    basket_rate = rates.mean(axis=1)
    basket_apr = float(basket_rate.mean() * R.HOURS_PER_YEAR * 100.0)
    mean_pearson = _mean_defined(p["pearson"] for p in hourly.values())
    passes = bool(mean_pearson is not None
                  and mean_pearson >= R.GATE_MIN_MEAN_PAIRWISE_PEARSON)
    gate = {"mean_pairwise_hourly_pearson": mean_pearson,
            "mean_pairwise_hourly_spearman":
                _mean_defined(p["spearman"] for p in hourly.values()),
            "mean_pairwise_daily_pearson":
                _mean_defined(p["pearson"] for p in daily_corr.values()),
            "min_mean_pairwise_pearson": R.GATE_MIN_MEAN_PAIRWISE_PEARSON,
            "hours": int(len(t)),
            "complete_days": int(n_days),
            "passes": passes}
    if mean_pearson is None:
        gate["reason"] = "undefined pairwise correlation (constant series)"
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "hours": int(len(t)),
            "complete_days": int(n_days),
            "per_coin": per_coin,
            "hourly_pairwise": hourly,
            "daily_pairwise": daily_corr,
            "basket_apr_pct": basket_apr,
            "basket_net_income_usd":
                float(basket_rate.sum() * R.NOTIONAL_USD * len(R.COINS)),
            "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    lines = []
    for label, p in res["hourly_pairwise"].items():
        d = res["daily_pairwise"][label]
        lines.append(
            f"CORR {label}: hourly pearson={p['pearson']:.3f} "
            f"spearman={p['spearman']:.3f} (n={p['n']}h) "
            f"daily-mean pearson={d['pearson']:.3f} "
            f"spearman={d['spearman']:.3f} (n={d['n']}d)")
    for coin, a in res["per_coin"].items():
        lines.append(
            f"LEVEL {coin}: apr={a['apr_pct']:.2f}% "
            f"net=${a['net_income_usd']:.0f} "
            f"hourly_std={a['hourly_std']:.2e} "
            f"pos_hours={100 * a['positive_hour_share']:.1f}%")
    g = res["gate"]
    lines.append(
        f"MEAN pairwise hourly pearson="
        f"{g['mean_pairwise_hourly_pearson']:.3f} "
        f"spearman={g['mean_pairwise_hourly_spearman']:.3f} "
        f"daily pearson={g['mean_pairwise_daily_pearson']:.3f} "
        f"basket_apr={res['basket_apr_pct']:.2f}%")
    return lines
