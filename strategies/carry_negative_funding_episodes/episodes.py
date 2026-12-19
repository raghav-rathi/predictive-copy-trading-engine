"""Negative-funding episodes for carry (batch 70).

Always-on short-perp carry bleeds whenever hourly funding goes
negative: the short pays the long. Headline APR hides how the
bleed is distributed -- many shallow hours vs rare deep
multi-day episodes, and the worst rolling week a holder must
sit through. This unit maps episodes per coin and for the
equal-weight basket. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_negative_funding_episodes import risk as R
from strategies.carry_negative_funding_episodes.funding_loader import (
    load_aligned)

__all__ = ["analyze_series", "episode_durations", "run_audit",
           "summary_lines"]


def _apr(rate):
    return float(rate * R.HOURS_PER_YEAR * 100.0)


def episode_durations(t_ms, rates):
    """Lengths (hours) of consecutive funding<0 runs; gaps break runs."""
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    durations, run = [], 0
    for i in range(len(r)):
        contiguous = i > 0 and t[i] - t[i - 1] == R.HOUR_MS
        if r[i] < 0 and (run == 0 or contiguous):
            run += 1
        elif r[i] < 0:            # gap inside a bleed: close, restart
            durations.append(run)
            run = 1
        elif run:
            durations.append(run)
            run = 0
    if run:
        durations.append(run)
    return durations


def worst_rolling_apr(rates, window=R.ROLLING_WINDOW_HOURS):
    """Minimum rolling-window mean funding, as APR %."""
    r = np.asarray(rates, dtype=float)
    if len(r) < window:
        return _apr(r.mean()) if len(r) else 0.0
    c = np.concatenate([[0.0], np.cumsum(r)])
    means = (c[window:] - c[:-window]) / window
    return _apr(means.min())


def analyze_series(label, t_ms, rates, notional_usd=R.NOTIONAL_USD):
    r = np.asarray(rates, dtype=float)
    neg = r[r < 0]
    durs = episode_durations(t_ms, r)
    d = np.asarray(durs, dtype=float)
    return {
        "label": label,
        "hours": int(len(r)),
        "apr_pct": _apr(r.mean()) if len(r) else 0.0,
        "negative_hours": int(len(neg)),
        "negative_share": float(len(neg) / len(r)) if len(r) else 0.0,
        "episode_count": int(len(durs)),
        "duration_hours": {
            "median": float(np.median(d)) if len(d) else 0.0,
            "p90": float(np.percentile(d, 90)) if len(d) else 0.0,
            "max": int(d.max()) if len(d) else 0,
            "mean": float(d.mean()) if len(d) else 0.0,
        },
        "min_rate_bp_per_hr": float(r.min() * 1e4) if len(r) else 0.0,
        "min_rate_apr_pct": _apr(r.min()) if len(r) else 0.0,
        "mean_negative_rate_apr_pct": _apr(neg.mean()) if len(neg) else 0.0,
        # Cumulative bleed: sum of negative hourly rates. As APR
        # drag it is that sum's contribution to overall APR (pp);
        # in dollars it is what the short paid on the notional.
        "cumulative_negative_apr_drag_pp":
            _apr(neg.sum() / len(r)) if len(r) else 0.0,
        "cumulative_negative_usd": float(neg.sum() * notional_usd),
        "worst_7d_rolling_apr_pct": worst_rolling_apr(r),
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    per_coin = {c: analyze_series(c, t, rates[:, i])
                for i, c in enumerate(R.COINS)}
    # Basket: equal-weight mean rate; $10k/coin => $30k notional.
    basket = analyze_series("BASKET", t, rates.mean(axis=1),
                            notional_usd=R.NOTIONAL_USD * len(R.COINS))
    gate = {"basket_negative_share": basket["negative_share"],
            "max_negative_share": R.GATE_MAX_NEGATIVE_SHARE,
            "basket_worst_7d_rolling_apr_pct":
                basket["worst_7d_rolling_apr_pct"],
            "min_worst_7d_apr_pct": R.GATE_MIN_WORST_7D_APR_PCT,
            "passes": bool(basket["negative_share"]
                           <= R.GATE_MAX_NEGATIVE_SHARE
                           and basket["worst_7d_rolling_apr_pct"]
                           >= R.GATE_MIN_WORST_7D_APR_PCT)}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "per_coin": per_coin, "basket": basket, "gate": gate,
            "verdict": "PASS" if gate["passes"] else "FAIL"}


def summary_lines(res):
    lines = []
    for label, a in list(res["per_coin"].items()) + [("BASKET", res["basket"])]:
        d = a["duration_hours"]
        lines.append(
            f"NEGFUND {label}: apr={a['apr_pct']:.2f}% "
            f"negShare={100 * a['negative_share']:.1f}% "
            f"episodes={a['episode_count']} durH median={d['median']:.0f} "
            f"p90={d['p90']:.0f} max={d['max']} "
            f"minRate={a['min_rate_bp_per_hr']:.2f}bp/hr "
            f"({a['min_rate_apr_pct']:.1f}% APR) "
            f"cumDrag={a['cumulative_negative_apr_drag_pp']:.2f}pp "
            f"(${a['cumulative_negative_usd']:.0f}) "
            f"worst7dAPR={a['worst_7d_rolling_apr_pct']:.2f}%")
    return lines
