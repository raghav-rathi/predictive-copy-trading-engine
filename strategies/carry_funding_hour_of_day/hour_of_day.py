"""Funding income by UTC hour of day for carry (batch 72).

Always-on delta-neutral carry (long spot / short perp) collects
hourly funding when positive, pays when negative. This unit
asks whether that income is concentrated in a few UTC hours:
mean rate and APR contribution per hour slot, best-4 vs worst-4
slot shares of total net income, and a Kruskal-Wallis
uniformity check across the 24 hour groups (numpy only).
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math

import numpy as np

from strategies.carry_funding_hour_of_day import risk as R
from strategies.carry_funding_hour_of_day.funding_loader import load_aligned

__all__ = ["analyze_series", "kruskal_wallis", "hour_slots",
           "run_audit", "summary_lines"]


def _gammaincc(a: float, x: float) -> float:
    """Regularized upper incomplete gamma Q(a, x).

    Series / continued-fraction expansions (Numerical Recipes
    gser/gcf); used for the chi-square survival function.
    """
    if x < 0 or a <= 0:
        return float("nan")
    if x == 0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1.0:  # series for P(a, x), return 1 - P
        ap, total, delta = a, 1.0 / a, 1.0 / a
        for _ in range(1000):
            ap += 1.0
            delta *= x / ap
            total += delta
            if abs(delta) < abs(total) * 1e-15:
                break
        return 1.0 - total * math.exp(-x + a * math.log(x) - gln)
    # continued fraction for Q(a, x) directly
    tiny = 1e-300
    b, c, d = x + 1.0 - a, 1.0 / tiny, 0.0
    d = 1.0 / b if b else 1.0 / tiny
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def _rankdata(x: np.ndarray) -> np.ndarray:
    """Average ranks (1-based), ties averaged. Numpy only."""
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x), dtype=float)
    ranks[order] = np.arange(1, len(x) + 1, dtype=float)
    sx = x[order]
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and sx[j + 1] == sx[i]:
            j += 1
        if j > i:
            ranks[order[i:j + 1]] = ranks[order[i:j + 1]].mean()
        i = j + 1
    return ranks


def kruskal_wallis(groups) -> dict:
    """Kruskal-Wallis H across groups, tie-corrected.

    H ~ chi-square(df = k - 1) under equal distributions.
    """
    groups = [np.asarray(g, dtype=float) for g in groups if len(g)]
    k = len(groups)
    if k < 2:
        return {"H": 0.0, "df": max(k - 1, 0), "p": 1.0, "groups": k}
    all_x = np.concatenate(groups)
    n = len(all_x)
    ranks = _rankdata(all_x)
    # tie correction factor
    _, tie_counts = np.unique(all_x, return_counts=True)
    tie_term = float(np.sum(tie_counts ** 3 - tie_counts))
    denom = n ** 3 - n
    correction = 1.0 - tie_term / denom if denom else 1.0
    start, stat = 0, 0.0
    for g in groups:
        r_sum = ranks[start:start + len(g)].sum()
        stat += r_sum ** 2 / len(g)
        start += len(g)
    h = (12.0 / (n * (n + 1.0))) * stat - 3.0 * (n + 1.0)
    if correction > 0:
        h /= correction
    h = max(float(h), 0.0)
    df = k - 1
    p = _gammaincc(df / 2.0, h / 2.0)
    return {"H": h, "df": df, "p": float(min(max(p, 0.0), 1.0)),
            "groups": k}


def hour_slots(t_ms) -> np.ndarray:
    """UTC hour-of-day (0-23) of hour-open ms timestamps."""
    return (np.asarray(t_ms, dtype=np.int64) // R.HOUR_MS) % 24


def analyze_series(label, t_ms, rates, notional_usd=R.NOTIONAL_USD):
    """Per-hour-slot funding stats for one rate series."""
    r = np.asarray(rates, dtype=float)
    hours = hour_slots(t_ms)
    total = float(r.sum())
    slots, groups = {}, []
    for h in range(24):
        g = r[hours == h]
        groups.append(g)
        mean = float(g.mean()) if len(g) else 0.0
        slots[str(h)] = {
            "hours": int(len(g)),
            "mean_rate": mean,
            # APR if every hour paid this slot's mean rate:
            "slot_apr_pct": mean * R.HOURS_PER_YEAR * 100.0,
            # This slot's slice of annual income (365 occurrences):
            "apr_contribution_pct": mean * R.DAYS_PER_YEAR * 100.0,
            "net_income_usd": float(g.sum() * notional_usd),
            "share_of_net": float(g.sum() / total) if total else 0.0,
            "positive_hour_share":
                float((g > 0).mean()) if len(g) else 0.0,
        }
    ranked = sorted(range(24), key=lambda h: -slots[str(h)]["net_income_usd"])
    k = R.BEST_WORST_HOURS
    best, worst = ranked[:k], ranked[-k:]
    return {
        "label": label,
        "hours": int(len(r)),
        "apr_pct": float(r.mean() * R.HOURS_PER_YEAR * 100.0) if len(r) else 0.0,
        "net_income_usd": total * notional_usd,
        "slots": slots,
        "best_hours": [int(h) for h in best],
        "worst_hours": [int(h) for h in worst],
        "best4_share_of_net":
            float(sum(slots[str(h)]["share_of_net"] for h in best)),
        "worst4_share_of_net":
            float(sum(slots[str(h)]["share_of_net"] for h in worst)),
        "kruskal_wallis": kruskal_wallis(groups),
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    per_coin = {c: analyze_series(c, t, rates[:, i])
                for i, c in enumerate(R.COINS)}
    basket = analyze_series("BASKET", t, rates.mean(axis=1),
                            notional_usd=R.NOTIONAL_USD * len(R.COINS))
    share = basket["best4_share_of_net"]
    passes = bool(basket["net_income_usd"] > 0
                  and share <= R.GATE_MAX_BEST4_SHARE)
    gate = {"basket_best4_share_of_net": share,
            "basket_best_hours_utc": basket["best_hours"],
            "max_best4_share_of_net": R.GATE_MAX_BEST4_SHARE,
            "uniform_share": R.BEST_WORST_HOURS / 24.0,
            "passes": passes}
    if basket["net_income_usd"] <= 0:
        gate["reason"] = "total net income <= 0; share undefined"
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "per_coin": per_coin, "basket": basket, "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    lines = []
    for label, a in list(res["per_coin"].items()) + [("BASKET", res["basket"])]:
        kw = a["kruskal_wallis"]
        best = ",".join(f"{h:02d}" for h in a["best_hours"])
        worst = ",".join(f"{h:02d}" for h in a["worst_hours"])
        lines.append(
            f"HOUR {label}: apr={a['apr_pct']:.2f}% "
            f"net=${a['net_income_usd']:.0f} "
            f"best4[{best}]Z={100 * a['best4_share_of_net']:.1f}% "
            f"worst4[{worst}]Z={100 * a['worst4_share_of_net']:.1f}% "
            f"KW H={kw['H']:.1f} df={kw['df']} p={kw['p']:.3g}")
    return lines
