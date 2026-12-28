"""Entry-date timing distribution of always-on basket carry
(batch 79).

$10k notional per coin ($30k basket), delta-neutral funding
carry: long spot / short perp, funding income on notional,
2%/yr spot drag while deployed, one round trip per hold
(9bp maker-haircut primary, 11bp taker sensitivity).

The always-on book is entered at every start offset stepped
daily (24h) from the window start and held a fixed horizon
(60d, 90d); only starts whose full horizon lies inside the
window count. Each start's net (funding - drag - one round
trip) is annualised on $30k, giving the distribution of
outcomes an investor would have drawn by start date alone.
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np

from strategies.carry_always_on_entry_timing import risk as R
from strategies.carry_always_on_entry_timing.funding_loader import load_aligned

__all__ = ["start_indices", "horizon_aprs", "distribution_stats",
           "evaluate_gate", "run_audit", "summary_lines"]


def start_indices(n_hours, horizon_hours, step_hours=R.STEP_HOURS):
    """Daily start offsets whose full horizon fits in n_hours."""
    if horizon_hours <= 0 or step_hours <= 0:
        raise ValueError("horizon and step must be positive")
    last = n_hours - horizon_hours
    if last < 0:
        return np.empty(0, dtype=int)
    return np.arange(0, last + 1, step_hours, dtype=int)


def horizon_aprs(basket_rates, horizon_hours, step_hours=R.STEP_HOURS,
                 round_trip_bp=R.ROUND_TRIP_BP,
                 drag_apr=R.SPOT_DRAG_APR,
                 notional=R.TOTAL_NOTIONAL_USD):
    """(start_idx array, net APR array) for every daily start.

    Net per start = funding - drag - one round trip, divided
    by notional x horizon_years.
    """
    basket_rates = np.asarray(basket_rates, dtype=float)
    starts = start_indices(len(basket_rates), horizon_hours, step_hours)
    if len(starts) == 0:
        return starts, np.empty(0, dtype=float)
    csum = np.concatenate([[0.0], np.cumsum(basket_rates)])
    funding_usd = (csum[starts + horizon_hours] - csum[starts]) * notional
    horizon_years = horizon_hours / R.HOURS_PER_YEAR
    drag_usd = drag_apr * notional * horizon_years
    fees_usd = round_trip_bp * 1e-4 * notional
    net_usd = funding_usd - drag_usd - fees_usd
    return starts, net_usd / (notional * horizon_years)


def distribution_stats(aprs, gate_apr=R.GATE_MIN_MEDIAN_60D_APR):
    """Distribution summary of per-start net APRs (fractions)."""
    aprs = np.asarray(aprs, dtype=float)
    if len(aprs) == 0:
        return {"n_starts": 0, "median_apr": None, "mean_apr": None,
                "p10_apr": None, "p25_apr": None, "p75_apr": None,
                "p90_apr": None, "min_apr": None, "max_apr": None,
                "frac_ge_gate": None, "frac_le_zero": None}
    p10, p25, median, p75, p90 = np.percentile(
        aprs, [10, 25, 50, 75, 90])
    return {
        "n_starts": int(len(aprs)),
        "median_apr": float(median),
        "mean_apr": float(aprs.mean()),
        "p10_apr": float(p10),
        "p25_apr": float(p25),
        "p75_apr": float(p75),
        "p90_apr": float(p90),
        "min_apr": float(aprs.min()),
        "max_apr": float(aprs.max()),
        "frac_ge_gate": float((aprs >= gate_apr).mean()),
        "frac_le_zero": float((aprs <= 0.0).mean()),
    }


def evaluate_gate(stats_60d):
    """Pre-registered gate on the 60d distribution (CALIBRATION)."""
    median, p10 = stats_60d["median_apr"], stats_60d["p10_apr"]
    passes = bool(median is not None and p10 is not None
                  and median >= R.GATE_MIN_MEDIAN_60D_APR
                  and p10 > R.GATE_MIN_P10_60D_APR)
    return {"median_60d_apr": median, "p10_60d_apr": p10,
            "min_median_60d_apr": R.GATE_MIN_MEDIAN_60D_APR,
            "min_p10_60d_apr_exclusive": R.GATE_MIN_P10_60D_APR,
            "passes": passes}


def _iso(t_ms):
    return datetime.fromtimestamp(t_ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    basket = rates.mean(axis=1)
    horizons = {}
    for days in R.HORIZONS_DAYS:
        hours = days * 24
        starts, aprs = horizon_aprs(basket, hours)
        _, taker_aprs = horizon_aprs(
            basket, hours, round_trip_bp=R.TAKER_ROUND_TRIP_BP)
        stats = distribution_stats(aprs)
        best = int(np.argmax(aprs)) if len(aprs) else None
        worst = int(np.argmin(aprs)) if len(aprs) else None
        horizons[f"{days}d"] = {
            "horizon_days": days,
            "horizon_hours": hours,
            **stats,
            "taker_11bp_median_apr": (float(np.median(taker_aprs))
                                      if len(taker_aprs) else None),
            "best_start": ({"start_idx": int(starts[best]),
                            "start_t_ms": int(t[starts[best]]),
                            "start_utc": _iso(int(t[starts[best]])),
                            "net_apr": float(aprs[best])}
                           if best is not None else None),
            "worst_start": ({"start_idx": int(starts[worst]),
                             "start_t_ms": int(t[starts[worst]]),
                             "start_utc": _iso(int(t[starts[worst]])),
                             "net_apr": float(aprs[worst])}
                            if worst is not None else None),
            "first_start_utc": _iso(int(t[starts[0]])) if len(starts) else None,
            "last_start_utc": _iso(int(t[starts[-1]])) if len(starts) else None,
        }
    gate = evaluate_gate(horizons["60d"])
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms": R.WINDOW_END_MS},
        "hours": int(len(t)),
        "notional_per_coin_usd": R.NOTIONAL_PER_COIN_USD,
        "total_notional_usd": R.TOTAL_NOTIONAL_USD,
        "step_hours": R.STEP_HOURS,
        "horizons": horizons,
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
    }


def summary_lines(res):
    lines = []
    for key in ("60d", "90d"):
        h = res["horizons"][key]
        lines.append(
            f"{key} hold, n={h['n_starts']} daily starts "
            f"({h['first_start_utc']} .. {h['last_start_utc']}): "
            f"median APR={100 * h['median_apr']:.2f}% "
            f"mean={100 * h['mean_apr']:.2f}% "
            f"p10={100 * h['p10_apr']:.2f}% p25={100 * h['p25_apr']:.2f}% "
            f"p75={100 * h['p75_apr']:.2f}% p90={100 * h['p90_apr']:.2f}% "
            f"min={100 * h['min_apr']:.2f}% max={100 * h['max_apr']:.2f}% "
            f"frac>=4.5%={h['frac_ge_gate']:.1%} "
            f"frac<=0={h['frac_le_zero']:.1%} "
            f"taker-median={100 * h['taker_11bp_median_apr']:.2f}%")
        lines.append(
            f"  best start {h['best_start']['start_utc']} "
            f"APR={100 * h['best_start']['net_apr']:.2f}%; "
            f"worst start {h['worst_start']['start_utc']} "
            f"APR={100 * h['worst_start']['net_apr']:.2f}%")
    return lines
