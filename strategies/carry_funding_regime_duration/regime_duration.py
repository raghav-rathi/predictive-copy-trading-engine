"""Funding regime persistence above the carry gate (batch 77).

Carry v2 enters above 0.0025%/hr with a 7-day minimum hold.
This measures how long above-gate (and negative) regimes
actually persist, per coin and for the equal-weight basket
mean rate. Gate in CALIBRATION.md. Paper only, no trades.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_regime_duration import risk as R
from strategies.carry_funding_regime_duration.funding_loader import (
    load_aligned)

__all__ = ["run_lengths", "regime_stats", "run_audit",
           "summary_lines"]


def run_lengths(mask, t_ms=None):
    """Lengths (hours) of consecutive True runs. If t_ms is
    given, a time gap != 1h also breaks a run."""
    mask = np.asarray(mask, dtype=bool)
    lengths, cur = [], 0
    for i, m in enumerate(mask):
        contiguous = (t_ms is None or i == 0
                      or int(t_ms[i]) - int(t_ms[i - 1]) == R.HOUR_MS)
        if m and (cur == 0 or contiguous):
            cur += 1
        elif m:                         # gap broke the run
            lengths.append(cur)
            cur = 1
        elif cur:
            lengths.append(cur)
            cur = 0
    if cur:
        lengths.append(cur)
    return lengths


def regime_stats(rates, t_ms=None, gate=R.GATE_RATE):
    """Above-gate run statistics + negative-regime summary."""
    rates = np.asarray(rates, dtype=float)
    n = len(rates)
    years = n / R.HOURS_PER_YEAR if n else 0.0

    def _stats(mask):
        lengths = run_lengths(mask, t_ms)
        arr = np.asarray(lengths, dtype=float)
        return {
            "runs": int(len(lengths)),
            "hours_in_regime": int(mask.sum()),
            "share_of_hours": float(mask.mean()) if n else None,
            "run_median_hours": float(np.median(arr)) if len(arr) else None,
            "run_mean_hours": float(arr.mean()) if len(arr) else None,
            "run_p90_hours": (float(np.percentile(arr, 90))
                              if len(arr) else None),
            "run_max_hours": int(arr.max()) if len(arr) else 0,
            "p_run_ge_24h": (float((arr >= 24).mean())
                             if len(arr) else None),
            "p_run_ge_168h": (float((arr >= R.MIN_HOLD_HOURS).mean())
                              if len(arr) else None),
            "entries_per_year_at_run_starts": (
                float(len(lengths) / years) if years else None),
        }

    return {"hours": int(n), "gate_rate": gate,
            "above_gate": _stats(rates > gate),
            "negative": _stats(rates < 0.0)}


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    per_coin = {R.COINS[j]: regime_stats(rates[:, j], t)
                for j in range(len(R.COINS))}
    basket = regime_stats(rates.mean(axis=1), t)
    median = basket["above_gate"]["run_median_hours"]
    passes = bool(median is not None
                  and median >= R.GATE_MIN_BASKET_MEDIAN_RUN_HOURS)
    gate = {"basket_median_run_hours": median,
            "min_median_run_hours": R.GATE_MIN_BASKET_MEDIAN_RUN_HOURS,
            "gate_rate": R.GATE_RATE, "passes": passes}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "hours": int(len(t)), "per_coin": per_coin,
            "basket": basket, "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def _line(name, s):
    a, neg = s["above_gate"], s["negative"]
    return (f"{name} above-gate runs={a['runs']} "
            f"median={a['run_median_hours']:.1f}h "
            f"mean={a['run_mean_hours']:.1f}h "
            f"p90={a['run_p90_hours']:.1f}h max={a['run_max_hours']}h "
            f"share={a['share_of_hours']:.1%} "
            f"P(>=24h)={a['p_run_ge_24h']:.1%} "
            f"P(>=168h)={a['p_run_ge_168h']:.1%} "
            f"entries/yr={a['entries_per_year_at_run_starts']:.1f} | "
            f"negative runs={neg['runs']} "
            f"median={neg['run_median_hours']:.1f}h "
            f"max={neg['run_max_hours']}h "
            f"share={neg['share_of_hours']:.1%}")


def summary_lines(res):
    lines = [_line(c, res["per_coin"][c]) for c in R.COINS]
    lines.append(_line("BASKET", res["basket"]))
    return lines
