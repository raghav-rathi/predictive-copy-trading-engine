"""UTC-weekday profile of carry funding APR (batch 76).

Batch 69 found weekend funding pays ~93% of weekday. Finer
question: is any UTC weekday reliably rich/dead enough (basket
APR spread across Mon..Sun) to be worth timing carry around?
Per coin and basket: APR by weekday of hour-open, max-min
spread, and Kruskal-Wallis H across the 7 weekday groups on
hourly basket rate as a secondary statistic.
Funding-income diagnostic only; spot leg/costs not modelled.
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_weekday_profile import risk as R
from strategies.carry_funding_weekday_profile.funding_loader import (
    load_aligned)

__all__ = ["weekday_of", "weekday_apr", "kruskal_wallis",
           "run_audit", "summary_lines"]


def weekday_of(t_ms):
    """UTC weekday Mon=0..Sun=6 for hour-open ms timestamps.
    Epoch day 0 (1970-01-01) was a Thursday (Mon=0 -> 3)."""
    day = np.asarray(t_ms, dtype=np.int64) // R.DAY_MS
    return (day + 3) % 7


def weekday_apr(t_ms, rates):
    """({weekday: {coin/basket APR%}}, {weekday: hours}, spreads).

    Basket rate = mean hourly rate across coins (APR on the
    full $30k basket notional)."""
    wd = weekday_of(t_ms)
    rates = np.asarray(rates, dtype=float)
    basket = rates.mean(axis=1)
    profile, hours = {}, {}
    for w in range(7):
        m = wd == w
        hours[R.WEEKDAYS[w]] = int(m.sum())
        if m.sum() == 0:
            profile[R.WEEKDAYS[w]] = {c: None for c in R.COINS}
            profile[R.WEEKDAYS[w]]["basket"] = None
            continue
        row = {R.COINS[j]: float(rates[m, j].mean()
                                 * R.HOURS_PER_YEAR * 100.0)
               for j in range(len(R.COINS))}
        row["basket"] = float(basket[m].mean()
                              * R.HOURS_PER_YEAR * 100.0)
        profile[R.WEEKDAYS[w]] = row
    spreads = {}
    for key in list(R.COINS) + ["basket"]:
        vals = [profile[d][key] for d in R.WEEKDAYS
                if profile[d][key] is not None]
        spreads[key] = (float(max(vals) - min(vals))
                        if len(vals) == 7 else None)
    return profile, hours, spreads


def kruskal_wallis(groups):
    """Kruskal-Wallis H (tie-corrected) + chi-square p if scipy
    is available. Returns dict; H/p None for degenerate input."""
    groups = [np.asarray(g, float) for g in groups
              if len(np.asarray(g, float)) > 0]
    k = len(groups)
    n_total = sum(len(g) for g in groups)
    if k < 2 or n_total <= k:
        return {"h": None, "p_value": None, "df": int(k - 1),
                "n": int(n_total), "groups": int(k)}
    pooled = np.concatenate(groups)
    order = np.argsort(pooled, kind="mergesort")
    ranks = np.empty(n_total, float)
    sorted_vals = pooled[order]
    i = 0
    tie_term = 0.0
    while i < n_total:  # average ranks within ties
        j = i
        while j + 1 < n_total and sorted_vals[j + 1] == sorted_vals[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        if j > i:
            tie_term += (j - i + 1) ** 3 - (j - i + 1)
        i = j + 1
    rank_sums, pos = [], 0
    for g in groups:
        rank_sums.append(ranks[pos:pos + len(g)].sum())
        pos += len(g)
    h = (12.0 / (n_total * (n_total + 1))
         * sum(rs ** 2 / len(g)
               for rs, g in zip(rank_sums, groups))
         - 3.0 * (n_total + 1))
    denom = 1.0 - tie_term / (n_total ** 3 - n_total)
    if denom > 0:
        h = h / denom
    p_value = None
    try:
        from scipy import stats as _stats
        p_value = float(_stats.chi2.sf(h, k - 1))
    except Exception:  # scipy unavailable: spread-only read
        p_value = None
    return {"h": float(h), "p_value": p_value, "df": int(k - 1),
            "n": int(n_total), "groups": int(k)}


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    profile, hours, spreads = weekday_apr(t, rates)
    wd = weekday_of(t)
    basket_rate = rates.mean(axis=1)
    kw = kruskal_wallis([basket_rate[wd == w] for w in range(7)])
    basket_aprs = {d: profile[d]["basket"] for d in R.WEEKDAYS}
    best = max(basket_aprs, key=lambda d: basket_aprs[d])
    worst = min(basket_aprs, key=lambda d: basket_aprs[d])
    passes = bool(spreads["basket"] is not None
                  and spreads["basket"]
                  <= R.GATE_MAX_WEEKDAY_APR_SPREAD_PP)
    gate = {"basket_weekday_apr_spread_pp": spreads["basket"],
            "max_spread_pp": R.GATE_MAX_WEEKDAY_APR_SPREAD_PP,
            "best_weekday": best, "worst_weekday": worst,
            "hours": int(len(t)), "passes": passes}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "hours": int(len(t)),
            "weekday_hours": hours,
            "weekday_apr_pct": profile,
            "weekday_apr_spread_pp": spreads,
            "kruskal_wallis_basket_hourly": kw,
            "basket_apr_pct": float(basket_rate.mean()
                                    * R.HOURS_PER_YEAR * 100.0),
            "basket_net_income_usd":
                float(basket_rate.sum() * R.NOTIONAL_USD * len(R.COINS)),
            "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    lines = []
    for d in R.WEEKDAYS:
        row = res["weekday_apr_pct"][d]
        coins = " ".join(f"{c}={row[c]:.2f}%" for c in R.COINS)
        lines.append(f"WEEKDAY {d} hours={res['weekday_hours'][d]} "
                     f"{coins} basket={row['basket']:.2f}%")
    kw = res["kruskal_wallis_basket_hourly"]
    p = "n/a" if kw["p_value"] is None else f"{kw['p_value']:.3g}"
    lines.append(
        f"SPREAD basket={res['weekday_apr_spread_pp']['basket']:.2f}pp "
        f"best={res['gate']['best_weekday']} "
        f"worst={res['gate']['worst_weekday']} "
        f"KW H={kw['h']:.2f} df={kw['df']} p={p} "
        f"basketAPR={res['basket_apr_pct']:.2f}%")
    return lines
