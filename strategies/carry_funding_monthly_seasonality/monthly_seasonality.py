"""Funding APR by calendar month for carry (batch 73).

Always-on delta-neutral carry (long spot / short perp) collects
hourly funding when positive, pays when negative. This unit
asks whether that income depends on the season: funding APR
and share of total income per UTC calendar month, per coin and
basket, with partial edge months (Mar/Dec) flagged and the
gate taken over full months Apr-Nov only.
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import calendar
from datetime import datetime, timezone

import numpy as np

from strategies.carry_funding_monthly_seasonality import risk as R
from strategies.carry_funding_monthly_seasonality.funding_loader import load_aligned

__all__ = ["analyze_series", "month_keys", "run_audit", "summary_lines"]


def month_keys(t_ms):
    """[(year, month), ...] UTC calendar month of hour-open ms."""
    return [(dt.year, dt.month) for dt in (
        datetime.fromtimestamp(int(x) / 1000.0, tz=timezone.utc)
        for x in np.asarray(t_ms, dtype=np.int64))]


def analyze_series(label, t_ms, rates, notional_usd=R.NOTIONAL_USD):
    """Per-calendar-month funding stats for one rate series."""
    r = np.asarray(rates, dtype=float)
    keys = month_keys(t_ms)
    total = float(r.sum())
    months = {}
    for key in sorted(set(keys)):
        year, month = key
        mask = np.array([k == key for k in keys], dtype=bool)
        g = r[mask]
        expected = calendar.monthrange(year, month)[1] * 24
        mean = float(g.mean()) if len(g) else 0.0
        share = float(g.sum() / total) if total else 0.0
        months[f"{year:04d}-{month:02d}"] = {
            "year": int(year),
            "month": int(month),
            "hours": int(len(g)),
            "expected_hours": int(expected),
            "partial": bool(len(g) < expected),
            "mean_rate": mean,
            # APR if every hour of a year paid this month's mean:
            "apr_pct": mean * R.HOURS_PER_YEAR * 100.0,
            "net_income_usd": float(g.sum() * notional_usd),
            "share_of_net": share,
            "share_of_total_income": share,
            "positive_hour_share":
                float((g > 0).mean()) if len(g) else 0.0,
        }
    full = {k: v for k, v in months.items()
            if v["month"] in R.FULL_MONTHS}
    if full:
        best_key = max(full, key=lambda k: full[k]["apr_pct"])
        worst_key = min(full, key=lambda k: full[k]["apr_pct"])
        spread = full[best_key]["apr_pct"] - full[worst_key]["apr_pct"]
        full_mean_apr = float(np.mean([v["apr_pct"]
                                       for v in full.values()]))
    else:
        best_key = worst_key = None
        spread = None
        full_mean_apr = None
    return {
        "label": label,
        "hours": int(len(r)),
        "apr_pct": float(r.mean() * R.HOURS_PER_YEAR * 100.0) if len(r) else 0.0,
        "net_income_usd": total * notional_usd,
        "months": months,
        "partial_months": [k for k, v in months.items() if v["partial"]],
        "full_months": sorted(full),
        "best_full_month": best_key,
        "worst_full_month": worst_key,
        "full_month_apr_spread_pp": spread,
        "full_month_mean_apr_pct": full_mean_apr,
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    per_coin = {c: analyze_series(c, t, rates[:, i])
                for i, c in enumerate(R.COINS)}
    basket = analyze_series("BASKET", t, rates.mean(axis=1),
                            notional_usd=R.NOTIONAL_USD * len(R.COINS))
    spread = basket["full_month_apr_spread_pp"]
    passes = bool(basket["net_income_usd"] > 0
                  and len(basket["full_months"]) >= 2
                  and spread is not None
                  and spread <= R.GATE_MAX_FULL_MONTH_APR_SPREAD_PP)
    gate = {"basket_full_month_apr_spread_pp": spread,
            "basket_best_full_month": basket["best_full_month"],
            "basket_worst_full_month": basket["worst_full_month"],
            "full_months": basket["full_months"],
            "partial_months_excluded": basket["partial_months"],
            "max_full_month_apr_spread_pp":
                R.GATE_MAX_FULL_MONTH_APR_SPREAD_PP,
            "passes": passes}
    if basket["net_income_usd"] <= 0:
        gate["reason"] = "total net income <= 0; seasonality moot"
    elif len(basket["full_months"]) < 2:
        gate["reason"] = "fewer than two Apr-Nov months present"
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "per_coin": per_coin, "basket": basket,
            "basket_apr_pct": basket["apr_pct"],
            "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    lines = []
    for label, a in list(res["per_coin"].items()) + [("BASKET", res["basket"])]:
        monthly = " ".join(
            f"{k[5:]}:{v['apr_pct']:.2f}%"
            f"({100 * v['share_of_net']:.1f}%"
            f"{',partial' if v['partial'] else ''})"
            for k, v in a["months"].items())
        spread = a["full_month_apr_spread_pp"]
        lines.append(
            f"MONTH {label}: apr={a['apr_pct']:.2f}% "
            f"net=${a['net_income_usd']:.0f} "
            f"full_spread={'n/a' if spread is None else f'{spread:.2f}pp'} "
            f"best={a['best_full_month']} worst={a['worst_full_month']} "
            f"[{monthly}]")
    return lines
