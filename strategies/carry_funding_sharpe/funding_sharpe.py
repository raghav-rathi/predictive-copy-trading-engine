"""Daily funding-income Sharpe/Sortino for carry (batch 73).

Always-on delta-neutral carry (long spot / short perp) collects
hourly funding when positive, pays when negative. This unit
asks how steady the daily funding-income stream is: mean/std
daily income, % positive days, and annualized (sqrt(365))
Sharpe and Sortino over complete UTC days. This is the Sharpe
of funding income alone, not a portfolio Sharpe.
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone

import numpy as np

from strategies.carry_funding_sharpe import risk as R
from strategies.carry_funding_sharpe.funding_loader import load_aligned

__all__ = ["analyze_series", "daily_income", "run_audit", "summary_lines"]

DAY_MS = 86_400_000


def daily_income(t_ms, rates, notional_usd=R.NOTIONAL_USD):
    """(complete-day dates, daily income $, partial-day dates).

    A UTC day is complete only with 24 aligned hourly rows;
    partial edge days are returned separately, never averaged in.
    """
    r = np.asarray(rates, dtype=float)
    t = np.asarray(t_ms, dtype=np.int64)
    days = t // DAY_MS
    dates, income, partial = [], [], []
    for day in sorted(set(days.tolist())):
        g = r[days == day]
        date = datetime.fromtimestamp(int(day) * DAY_MS / 1000.0,
                                      tz=timezone.utc).date().isoformat()
        if len(g) == 24:
            dates.append(date)
            income.append(float(g.sum() * notional_usd))
        else:
            partial.append(date)
    return dates, np.asarray(income, dtype=float), partial


def analyze_series(label, t_ms, rates, notional_usd=R.NOTIONAL_USD):
    """Daily funding-income risk stats for one rate series."""
    r = np.asarray(rates, dtype=float)
    dates, daily, partial = daily_income(t_ms, r, notional_usd)
    n = len(daily)
    mean = float(daily.mean()) if n else 0.0
    std = float(daily.std(ddof=1)) if n > 1 else 0.0
    downside = (float(np.sqrt(np.mean(np.minimum(daily, 0.0) ** 2)))
                if n else 0.0)
    ann = math.sqrt(R.DAYS_PER_YEAR)
    sharpe = mean / std * ann if std > 0 else None
    # No negative day => Sortino denominator is zero: the ratio
    # is undefined/infinite, reported as null, never a big number.
    sortino = mean / downside * ann if downside > 0 else None
    best = int(np.argmax(daily)) if n else None
    worst = int(np.argmin(daily)) if n else None
    return {
        "label": label,
        "hours": int(len(r)),
        "notional_usd": float(notional_usd),
        "apr_pct": float(r.mean() * R.HOURS_PER_YEAR * 100.0) if len(r) else 0.0,
        "net_income_usd": float(r.sum() * notional_usd),
        "complete_days": int(n),
        "partial_days_excluded": partial,
        "daily_mean_usd": mean,
        "daily_std_usd": std,
        "daily_median_usd": float(np.median(daily)) if n else 0.0,
        "daily_min_usd": float(daily.min()) if n else 0.0,
        "daily_max_usd": float(daily.max()) if n else 0.0,
        "best_day": dates[best] if best is not None else None,
        "worst_day": dates[worst] if worst is not None else None,
        "positive_day_share": float((daily > 0).mean()) if n else 0.0,
        "negative_days": int((daily < 0).sum()) if n else 0,
        "downside_deviation_usd": downside,
        "sharpe_annualized": sharpe,
        "sortino_annualized": sortino,
        "sortino_note": (None if sortino is not None else
                         "undefined (no negative complete day)"),
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    per_coin = {c: analyze_series(c, t, rates[:, i])
                for i, c in enumerate(R.COINS)}
    basket = analyze_series("BASKET", t, rates.mean(axis=1),
                            notional_usd=R.NOTIONAL_USD * len(R.COINS))
    sharpe = basket["sharpe_annualized"]
    passes = bool(basket["complete_days"] >= 2
                  and sharpe is not None
                  and sharpe >= R.GATE_MIN_BASKET_DAILY_SHARPE)
    gate = {"basket_daily_sharpe_annualized": sharpe,
            "basket_daily_sortino_annualized":
                basket["sortino_annualized"],
            "min_basket_daily_sharpe": R.GATE_MIN_BASKET_DAILY_SHARPE,
            "complete_days": basket["complete_days"],
            "passes": passes}
    if basket["complete_days"] < 2:
        gate["reason"] = "fewer than two complete UTC days"
    elif sharpe is None:
        gate["reason"] = "zero daily-income dispersion"
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "per_coin": per_coin, "basket": basket,
            "basket_apr_pct": basket["apr_pct"],
            "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    lines = []
    for label, a in list(res["per_coin"].items()) + [("BASKET", res["basket"])]:
        sharpe = a["sharpe_annualized"]
        sortino = a["sortino_annualized"]
        lines.append(
            f"SHARPE {label}: apr={a['apr_pct']:.2f}% "
            f"net=${a['net_income_usd']:.0f} days={a['complete_days']} "
            f"daily mean=${a['daily_mean_usd']:.2f} "
            f"std=${a['daily_std_usd']:.2f} "
            f"pos_days={100 * a['positive_day_share']:.1f}% "
            f"sharpe={'n/a' if sharpe is None else f'{sharpe:.2f}'} "
            f"sortino={'undefined(no neg day)' if sortino is None else f'{sortino:.2f}'}")
    return lines
