"""Smoothed (trailing-72h-mean) carry gate diagnostic (batch 78).

Batch 77 showed hourly funding above 2.5e-5/hr persists a
median 1h: a gated-entry + 7-day-hold design cannot work on
the hourly print; the alternatives were always-on carry or a
smoothed-rate gate. This tests the smoothed gate: basket =
mean hourly funding across BTC/ETH/HYPE; gate ON at hour t
iff the trailing 72h mean of basket funding over hours < t
(causal, no lookahead) is >= 1.25e-5/hr (HL default rate).

Reports ON run-length distribution and forward-7d (168h,
hours t..t+167) realised basket funding APR conditional on
ON vs the unconditional forward-7d APR over the same eligible
hours (gate defined and full forward window available).
Per-coin 72h-mean gates are a sensitivity. Gate in
CALIBRATION.md. Paper only, no trades.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_smoothed_gate import risk as R
from strategies.carry_smoothed_gate.funding_loader import load_aligned

__all__ = ["trailing_mean", "run_lengths", "gate_stats",
           "run_audit", "summary_lines"]


def trailing_mean(rates, window=R.TRAILING_HOURS):
    """Causal trailing mean: out[i] = mean(rates[i-window:i]).

    Uses only hours < i; out[:window] is NaN (undefined).
    """
    rates = np.asarray(rates, dtype=float)
    out = np.full(len(rates), np.nan)
    if len(rates) > window:
        csum = np.concatenate([[0.0], np.cumsum(rates)])
        out[window:] = ((csum[window:len(rates)]
                         - csum[:len(rates) - window]) / window)
    return out


def run_lengths(mask, t_ms=None):
    """Lengths (hours) of consecutive True runs; a time gap
    != 1h also breaks a run when t_ms is given."""
    mask = np.asarray(mask, dtype=bool)
    lengths, cur = [], 0
    for i, m in enumerate(mask):
        contiguous = (t_ms is None or i == 0
                      or int(t_ms[i]) - int(t_ms[i - 1]) == R.HOUR_MS)
        if m and (cur == 0 or contiguous):
            cur += 1
        elif m:
            lengths.append(cur)
            cur = 1
        elif cur:
            lengths.append(cur)
            cur = 0
    if cur:
        lengths.append(cur)
    return lengths


def _forward_apr(rates, fwd=R.FORWARD_HOURS):
    """Forward fwd-hour mean rate annualised, per start hour.

    out[i] = mean(rates[i:i+fwd]) * 8760; NaN where the full
    forward window is unavailable.
    """
    rates = np.asarray(rates, dtype=float)
    out = np.full(len(rates), np.nan)
    if len(rates) >= fwd:
        csum = np.concatenate([[0.0], np.cumsum(rates)])
        out[:len(rates) - fwd + 1] = (
            (csum[fwd:] - csum[:-fwd]) / fwd * R.HOURS_PER_YEAR)
    return out


def gate_stats(rates, t_ms=None, gate=R.GATE_RATE,
               trailing=R.TRAILING_HOURS, forward=R.FORWARD_HOURS):
    """ON-run distribution + conditional vs unconditional APR."""
    rates = np.asarray(rates, dtype=float)
    tm = trailing_mean(rates, trailing)
    defined = ~np.isnan(tm)
    on = defined & (tm >= gate * (1 - 1e-9))  # float tolerance
    lengths = run_lengths(on[defined],
                          None if t_ms is None else np.asarray(t_ms)[defined])
    arr = np.asarray(lengths, dtype=float)
    fwd_apr = _forward_apr(rates, forward)
    eligible = defined & ~np.isnan(fwd_apr)
    on_eligible = eligible & on
    return {
        "hours": int(len(rates)),
        "defined_hours": int(defined.sum()),
        "on_hours": int(on.sum()),
        "share_on_of_defined": (float(on.sum() / defined.sum())
                                if defined.sum() else None),
        "on_runs": int(len(lengths)),
        "on_run_median_hours": float(np.median(arr)) if len(arr) else None,
        "on_run_mean_hours": float(arr.mean()) if len(arr) else None,
        "on_run_p90_hours": (float(np.percentile(arr, 90))
                             if len(arr) else None),
        "on_run_max_hours": int(arr.max()) if len(arr) else 0,
        "eligible_hours": int(eligible.sum()),
        "on_eligible_hours": int(on_eligible.sum()),
        "forward_apr_on": (float(fwd_apr[on_eligible].mean())
                           if on_eligible.sum() else None),
        "forward_apr_unconditional": (float(fwd_apr[eligible].mean())
                                      if eligible.sum() else None),
        "whole_window_apr": (float(rates.mean() * R.HOURS_PER_YEAR)
                             if len(rates) else None),
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    basket_rates = rates.mean(axis=1)
    basket = gate_stats(basket_rates, t)
    per_coin = {R.COINS[j]: gate_stats(rates[:, j], t)
                for j in range(len(R.COINS))}
    median = basket["on_run_median_hours"]
    cond, uncond = (basket["forward_apr_on"],
                    basket["forward_apr_unconditional"])
    passes = bool(median is not None
                  and median >= R.GATE_MIN_MEDIAN_ON_RUN_HOURS
                  and cond is not None and uncond is not None
                  and cond >= uncond)
    gate = {"basket_median_on_run_hours": median,
            "min_median_on_run_hours": R.GATE_MIN_MEDIAN_ON_RUN_HOURS,
            "forward_apr_on": cond,
            "forward_apr_unconditional": uncond,
            "gate_rate": R.GATE_RATE, "passes": passes}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "hours": int(len(t)), "basket": basket,
            "per_coin": per_coin, "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def _line(name, s):
    return (f"{name} ON share={s['share_on_of_defined']:.1%} "
            f"runs={s['on_runs']} median={s['on_run_median_hours']:.1f}h "
            f"mean={s['on_run_mean_hours']:.1f}h "
            f"p90={s['on_run_p90_hours']:.1f}h max={s['on_run_max_hours']}h | "
            f"fwd7d APR ON={100 * s['forward_apr_on']:.2f}% "
            f"uncond={100 * s['forward_apr_unconditional']:.2f}% "
            f"whole-window={100 * s['whole_window_apr']:.2f}%")


def summary_lines(res):
    lines = [_line("BASKET", res["basket"])]
    lines += [_line(c, res["per_coin"][c]) for c in R.COINS]
    return lines
