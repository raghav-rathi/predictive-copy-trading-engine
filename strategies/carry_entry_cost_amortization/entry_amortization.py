"""Entry-cost amortisation of always-on basket carry (batch 80).

For every possible entry day (consecutive non-overlapping
24h blocks from the window start), breakeven hold in days
= one-off round-trip cost / that entry day's daily net
funding accrual (24h funding minus one day of 2%/yr spot
drag), under taker 11bp / maker-naive 3bp / maker-haircut
9bp round trips. Non-positive accrual never breaks even.
A realised-cumulative diagnostic (actual days from each
entry block start until cumulative net funding covers the
cost, right-censored at the window end) bounds the
one-day-rate extrapolation. Gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_entry_cost_amortization import risk as R
from strategies.carry_entry_cost_amortization.funding_loader import (
    load_aligned)

__all__ = ["daily_net_accrual", "breakeven_days",
           "summarize_breakevens", "realized_breakeven_days",
           "summarize_realized", "evaluate_gate", "run_audit",
           "summary_lines"]


def daily_net_accrual(hourly_rates, drag_apr=R.SPOT_DRAG_APR):
    """Per-entry-day net accrual (fraction of notional).

    Partitions hourly rates into consecutive 24h blocks
    (trailing partial block dropped); each block's funding
    sum minus one day of drag (drag_apr * 24/8760).
    """
    rates = np.asarray(hourly_rates, dtype=float)
    n_blocks = len(rates) // R.HOURS_PER_DAY
    if n_blocks == 0:
        raise ValueError("need at least 24 hourly rates")
    blocks = rates[:n_blocks * R.HOURS_PER_DAY].reshape(
        n_blocks, R.HOURS_PER_DAY)
    drag_per_day = drag_apr * R.HOURS_PER_DAY / R.HOURS_PER_YEAR
    return blocks.sum(axis=1) - drag_per_day


def breakeven_days(daily_accrual, round_trip_bp):
    """Round-trip cost / daily accrual; inf if accrual <= 0."""
    accrual = np.asarray(daily_accrual, dtype=float)
    cost = round_trip_bp * 1e-4
    out = np.full(accrual.shape, np.inf)
    pos = accrual > 0
    out[pos] = cost / accrual[pos]
    return out


def summarize_breakevens(daily_accrual, round_trip_bp):
    """Distribution of breakeven holds over all entry days.

    Quantiles over positive-accrual (finite) entry days;
    >30d / >90d shares over ALL entry days, infinite
    breakevens included.
    """
    accrual = np.asarray(daily_accrual, dtype=float)
    be = breakeven_days(accrual, round_trip_bp)
    finite = be[np.isfinite(be)]
    if len(finite) == 0:
        raise ValueError("no positive-accrual entry days")
    return {
        "round_trip_bp": float(round_trip_bp),
        "n_entry_days": int(len(be)),
        "n_positive_accrual": int(len(finite)),
        "share_nonpositive_accrual": float(
            np.mean(accrual <= 0)),
        "median_days": float(np.median(finite)),
        "p10_days": float(np.percentile(finite, 10)),
        "p90_days": float(np.percentile(finite, 90)),
        "share_gt_30d": float(np.mean(be > 30.0)),
        "share_gt_90d": float(np.mean(be > 90.0)),
    }


def realized_breakeven_days(hourly_rates, round_trip_bp,
                            drag_apr=R.SPOT_DRAG_APR):
    """Actual days from each entry block start to cover cost.

    Cumulative hourly net funding (rate - drag/8760) from
    the block start; first hour it reaches the round-trip
    cost, in days ((hours elapsed)/24). inf = right-
    censored: not covered before the window end.
    """
    rates = np.asarray(hourly_rates, dtype=float)
    net_hourly = rates - drag_apr / R.HOURS_PER_YEAR
    cum = np.concatenate([[0.0], np.cumsum(net_hourly)])
    cost = round_trip_bp * 1e-4
    n_blocks = len(rates) // R.HOURS_PER_DAY
    out = np.full(n_blocks, np.inf)
    for b in range(n_blocks):
        start = b * R.HOURS_PER_DAY
        rel = cum[start + 1:] - cum[start]
        hit = np.flatnonzero(rel >= cost - 1e-12)
        if len(hit):
            out[b] = (hit[0] + 1) / R.HOURS_PER_DAY
    return out


def summarize_realized(hourly_rates, round_trip_bp):
    """Realised breakeven distribution (diagnostic, ungated)."""
    be = realized_breakeven_days(hourly_rates, round_trip_bp)
    finite = be[np.isfinite(be)]
    return {
        "round_trip_bp": float(round_trip_bp),
        "n_entry_days": int(len(be)),
        "share_censored": float(np.mean(~np.isfinite(be))),
        "median_days": (float(np.median(finite))
                        if len(finite) else None),
        "p10_days": (float(np.percentile(finite, 10))
                     if len(finite) else None),
        "p90_days": (float(np.percentile(finite, 90))
                     if len(finite) else None),
        "share_gt_30d_or_censored": float(np.mean(be > 30.0)),
        "share_gt_90d_or_censored": float(np.mean(be > 90.0)),
    }


def evaluate_gate(basket_summary):
    """Pre-registered gate on the maker-haircut summary."""
    passes = bool(
        basket_summary["median_days"] < R.GATE_MAX_MEDIAN_DAYS
        and basket_summary["p90_days"] < R.GATE_MAX_P90_DAYS)
    return {"cost_model": R.GATE_COST_MODEL,
            "median_days": basket_summary["median_days"],
            "max_median_days": R.GATE_MAX_MEDIAN_DAYS,
            "p90_days": basket_summary["p90_days"],
            "max_p90_days": R.GATE_MAX_P90_DAYS,
            "share_nonpositive_accrual":
                basket_summary["share_nonpositive_accrual"],
            "passes": passes}


def _series_block(hourly_rates, notional):
    daily = daily_net_accrual(hourly_rates)
    years = len(hourly_rates) / R.HOURS_PER_YEAR
    funding_usd = float(np.sum(hourly_rates) * notional)
    drag_usd = R.SPOT_DRAG_APR * notional * years
    return {
        "funding_income_usd": funding_usd,
        "spot_drag_usd": drag_usd,
        "net_after_drag_and_9bp_rt_usd": funding_usd - drag_usd
        - R.COST_MODELS_BP[R.GATE_COST_MODEL] * 1e-4 * notional,
        "mean_daily_net_accrual_bp": float(daily.mean() * 1e4),
        "median_daily_net_accrual_bp": float(
            np.median(daily) * 1e4),
        "by_cost_model": {
            name: summarize_breakevens(daily, bp)
            for name, bp in R.COST_MODELS_BP.items()},
        "realized_by_cost_model": {
            name: summarize_realized(hourly_rates, bp)
            for name, bp in R.COST_MODELS_BP.items()},
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    basket_rates = rates.mean(axis=1)
    basket = _series_block(basket_rates, R.TOTAL_NOTIONAL_USD)
    per_coin = {coin: _series_block(rates[:, j],
                                    R.NOTIONAL_PER_COIN_USD)
                for j, coin in enumerate(R.COINS)}
    gate = evaluate_gate(
        basket["by_cost_model"][R.GATE_COST_MODEL])
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms": R.WINDOW_END_MS},
        "hours": int(len(t)),
        "years": len(t) / R.HOURS_PER_YEAR,
        "notional_per_coin_usd": R.NOTIONAL_PER_COIN_USD,
        "total_notional_usd": R.TOTAL_NOTIONAL_USD,
        "spot_drag_apr": R.SPOT_DRAG_APR,
        "cost_models_bp": dict(R.COST_MODELS_BP),
        "basket": basket,
        "per_coin": per_coin,
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
    }


def summary_lines(res):
    lines = []
    for label, block in [("basket", res["basket"])] + list(
            res["per_coin"].items()):
        lines.append(
            f"{label}: mean daily net accrual "
            f"{block['mean_daily_net_accrual_bp']:.2f}bp, median "
            f"{block['median_daily_net_accrual_bp']:.2f}bp")
        for name, s in block["by_cost_model"].items():
            lines.append(
                f"  {name}: median {s['median_days']:.1f}d "
                f"p10 {s['p10_days']:.1f}d p90 {s['p90_days']:.1f}d "
                f">30d {100 * s['share_gt_30d']:.1f}% "
                f">90d {100 * s['share_gt_90d']:.1f}% "
                f"nonpos {100 * s['share_nonpositive_accrual']:.1f}%")
        r = block["realized_by_cost_model"][R.GATE_COST_MODEL]
        lines.append(
            f"  realised {R.GATE_COST_MODEL}: median "
            f"{r['median_days']:.1f}d p90 {r['p90_days']:.1f}d "
            f"censored {100 * r['share_censored']:.1f}%")
    return lines
