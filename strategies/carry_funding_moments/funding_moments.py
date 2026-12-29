"""Distribution anatomy of hourly funding (batch 80).

Per coin and basket (mean of coin rates, equal notional):
mean, std, skewness, excess kurtosis, quantiles, income
share of the top-decile and top-1% hours, share of
negative hours, longest negative run. Gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math

import numpy as np

from strategies.carry_funding_moments import risk as R
from strategies.carry_funding_moments.funding_loader import load_aligned

__all__ = ["moments", "top_income_share",
           "longest_negative_run", "summarize_series",
           "evaluate_gate", "run_audit", "summary_lines"]


def moments(rates):
    """Mean/std/skew/excess-kurtosis, population moments."""
    x = np.asarray(rates, dtype=float)
    if len(x) == 0:
        raise ValueError("empty series")
    mean = float(x.mean())
    centred = x - mean
    m2 = float(np.mean(centred ** 2))
    if m2 == 0.0:
        return {"mean": mean, "std": 0.0, "skew": 0.0,
                "excess_kurtosis": 0.0}
    m3 = float(np.mean(centred ** 3))
    m4 = float(np.mean(centred ** 4))
    return {"mean": mean, "std": math.sqrt(m2),
            "skew": m3 / m2 ** 1.5,
            "excess_kurtosis": m4 / m2 ** 2 - 3.0}


def top_income_share(rates, frac):
    """Share of net total income from the top `frac` hours.

    Top-k with k = ceil(frac * n); denominator is the net
    sum of all hours (negatives included).
    """
    x = np.asarray(rates, dtype=float)
    if len(x) == 0 or not 0.0 < frac <= 1.0:
        raise ValueError("need non-empty series and 0 < frac <= 1")
    total = float(x.sum())
    if total == 0.0:
        raise ValueError("total income is zero; share undefined")
    k = max(1, math.ceil(frac * len(x)))
    top = np.partition(x, len(x) - k)[len(x) - k:]
    return float(top.sum() / total)


def longest_negative_run(rates):
    """Longest run of consecutive hours with rate < 0."""
    longest = current = 0
    for r in np.asarray(rates, dtype=float):
        current = current + 1 if r < 0 else 0
        longest = max(longest, current)
    return int(longest)


def summarize_series(rates):
    x = np.asarray(rates, dtype=float)
    out = {"n_hours": int(len(x)),
           "total_rate_sum": float(x.sum())}
    out.update(moments(x))
    out["quantiles"] = {
        f"p{q}": float(np.percentile(x, q)) for q in R.QUANTILES}
    for name, frac in R.TOP_FRACTIONS.items():
        out[f"{name}_income_share"] = top_income_share(x, frac)
    out["share_hours_negative"] = float(np.mean(x < 0))
    out["longest_negative_run_hours"] = longest_negative_run(x)
    # Annualised gross funding APR at the mean hourly rate,
    # for scale against the batch-79 carry accounting.
    out["gross_funding_apr_at_mean"] = out["mean"] * R.HOURS_PER_YEAR
    return out


def evaluate_gate(basket_summary):
    """Pre-registered gate: basket top-decile share < 50%."""
    share = basket_summary["top_decile_income_share"]
    return {"basket_top_decile_income_share": share,
            "max_top_decile_share": R.GATE_MAX_TOP_DECILE_SHARE,
            "passes": bool(share < R.GATE_MAX_TOP_DECILE_SHARE)}


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    basket = summarize_series(rates.mean(axis=1))
    per_coin = {coin: summarize_series(rates[:, j])
                for j, coin in enumerate(R.COINS)}
    gate = evaluate_gate(basket)
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms": R.WINDOW_END_MS},
        "hours": int(len(t)),
        "years": len(t) / R.HOURS_PER_YEAR,
        "notional_per_coin_usd": R.NOTIONAL_PER_COIN_USD,
        "total_notional_usd": R.TOTAL_NOTIONAL_USD,
        "basket": basket,
        "per_coin": per_coin,
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
    }


def summary_lines(res):
    lines = []
    for label, s in [("basket", res["basket"])] + list(
            res["per_coin"].items()):
        q = s["quantiles"]
        lines.append(
            f"{label}: mean {s['mean'] * 1e4:.3f}bp/h "
            f"({100 * s['gross_funding_apr_at_mean']:.2f}% APR) "
            f"std {s['std'] * 1e4:.3f}bp skew {s['skew']:.2f} "
            f"exkurt {s['excess_kurtosis']:.2f}")
        lines.append(
            f"  quantiles bp/h: p1 {q['p1'] * 1e4:.3f} "
            f"p5 {q['p5'] * 1e4:.3f} p25 {q['p25'] * 1e4:.3f} "
            f"p50 {q['p50'] * 1e4:.3f} p75 {q['p75'] * 1e4:.3f} "
            f"p95 {q['p95'] * 1e4:.3f} p99 {q['p99'] * 1e4:.3f}")
        lines.append(
            f"  top-decile share "
            f"{100 * s['top_decile_income_share']:.1f}% "
            f"top-1% share {100 * s['top_1pct_income_share']:.1f}% "
            f"neg hours {100 * s['share_hours_negative']:.1f}% "
            f"longest neg run {s['longest_negative_run_hours']}h")
    return lines
