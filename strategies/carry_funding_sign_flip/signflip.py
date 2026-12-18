"""Funding sign-run anatomy (batch 69).

How often does hourly funding flip sign, how long do positive
runs last, and what share of hours pay the carry book? A carry
that flips every few hours cannot be harvested with 7-day holds
without bleeding through negative stretches. Gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_sign_flip import risk as R
from strategies.carry_funding_sign_flip.funding_loader import load_funding

__all__ = ["analyze_series", "run_lengths", "run_audit", "summary_lines"]


def run_lengths(signs):
    """Lengths of consecutive equal-sign runs (signs in {-1,0,1})."""
    signs = np.asarray(signs)
    if len(signs) == 0:
        return []
    breaks = np.nonzero(np.diff(signs) != 0)[0]
    starts = np.concatenate([[0], breaks + 1])
    ends = np.concatenate([breaks, [len(signs) - 1]])
    return [(int(signs[s]), int(e - s + 1)) for s, e in zip(starts, ends)]


def analyze_series(label, t_ms, rates):
    r = np.asarray(rates, dtype=float)
    signs = np.sign(r).astype(int)
    runs = run_lengths(signs)
    pos_runs = [n for s, n in runs if s > 0]
    neg_runs = [n for s, n in runs if s < 0]
    flips = max(0, len(runs) - 1)
    return {"label": label, "hours": int(len(r)),
            "positive_share": float((r > 0).mean()) if len(r) else 0.0,
            "negative_share": float((r < 0).mean()) if len(r) else 0.0,
            "flips": int(flips),
            "flips_per_day": float(flips / (len(r) / 24.0)) if len(r) else 0.0,
            "positive_runs": len(pos_runs), "negative_runs": len(neg_runs),
            "median_positive_run_h": float(np.median(pos_runs)) if pos_runs else 0.0,
            "mean_positive_run_h": float(np.mean(pos_runs)) if pos_runs else 0.0,
            "max_positive_run_h": int(max(pos_runs)) if pos_runs else 0,
            "median_negative_run_h": float(np.median(neg_runs)) if neg_runs else 0.0,
            "max_negative_run_h": int(max(neg_runs)) if neg_runs else 0,
            "_pos_runs": pos_runs}


def run_audit(funding_dir=None):
    per_coin, pooled_pos_runs, pos_hours, total_hours = {}, [], 0, 0
    for coin in R.COINS:
        t, r = load_funding(coin, funding_dir) if funding_dir else load_funding(coin)
        a = analyze_series(coin, t, r)
        pooled_pos_runs.extend(a.pop("_pos_runs"))
        pos_hours += a["positive_share"] * a["hours"]
        total_hours += a["hours"]
        per_coin[coin] = a
    basket_share = pos_hours / total_hours if total_hours else 0.0
    pooled_median = float(np.median(pooled_pos_runs)) if pooled_pos_runs else 0.0
    gate = {"basket_positive_share": basket_share,
            "min_positive_share": R.GATE_MIN_POSITIVE_SHARE,
            "pooled_median_positive_run_h": pooled_median,
            "min_median_positive_run_h": R.GATE_MIN_MEDIAN_POSITIVE_RUN_H,
            "passes": bool(basket_share >= R.GATE_MIN_POSITIVE_SHARE
                           and pooled_median >= R.GATE_MIN_MEDIAN_POSITIVE_RUN_H)}
    return {"window": {"start_ms": R.WINDOW_START_MS, "end_ms": R.WINDOW_END_MS},
            "per_coin": per_coin, "gate": gate,
            "verdict": "PASS" if gate["passes"] else "FAIL"}


def summary_lines(res):
    lines = []
    for coin, a in res["per_coin"].items():
        lines.append(f"SIGNFLIP {coin}: posShare={100 * a['positive_share']:.1f}% "
                     f"flips/day={a['flips_per_day']:.2f} "
                     f"medPosRun={a['median_positive_run_h']:.0f}h "
                     f"maxPosRun={a['max_positive_run_h']}h "
                     f"medNegRun={a['median_negative_run_h']:.0f}h "
                     f"maxNegRun={a['max_negative_run_h']}h")
    g = res["gate"]
    lines.append(f"SIGNFLIP basket posShare={100 * g['basket_positive_share']:.1f}% "
                 f"pooledMedPosRun={g['pooled_median_positive_run_h']:.0f}h")
    return lines
