"""Spot-leg drag sweep of always-on basket carry (batch 79).

$10k notional per coin ($30k basket), delta-neutral funding
carry, always-on for the full window: funding income minus
spot drag (swept 0-5%/yr) minus one round trip (9bp
maker-haircut primary, 11bp taker column), annualised on
$30k. Net APR is affine in drag with slope -1; breakeven
drags (net APR = 4.5% gate, net APR = 0) come from linear
interpolation of the sweep, per basket and per coin.
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_spot_leg_drag_sweep import risk as R
from strategies.carry_spot_leg_drag_sweep.funding_loader import load_aligned

__all__ = ["net_apr", "drag_sweep", "breakeven_drag",
           "affine_check", "evaluate_gate", "run_audit",
           "summary_lines"]


def net_apr(funding_usd, drag_apr, round_trip_bp=R.ROUND_TRIP_BP,
            notional=R.TOTAL_NOTIONAL_USD, years=1.0):
    """Net APR: (funding - drag - one round trip) annualised."""
    if years <= 0 or notional <= 0:
        raise ValueError("years and notional must be positive")
    fees_usd = round_trip_bp * 1e-4 * notional
    net_usd = funding_usd - drag_apr * notional * years - fees_usd
    return net_usd / (notional * years)


def drag_sweep(funding_usd, drags=R.DRAG_SWEEP_APR,
               round_trip_bp=R.ROUND_TRIP_BP,
               notional=R.TOTAL_NOTIONAL_USD, years=1.0):
    """[{drag_apr, net_apr}] over the drag grid, in grid order."""
    return [{"drag_apr": float(d),
             "net_apr": float(net_apr(funding_usd, d, round_trip_bp,
                                      notional, years))}
            for d in drags]


def breakeven_drag(sweep, target_apr):
    """Drag where net APR = target, by linear interpolation.

    Uses the first sweep segment bracketing the target; if the
    target lies outside the swept APR range, extrapolates the
    affine line from the two nearest sweep points and flags
    it. Returns {drag_apr, extrapolated}.
    """
    drags = np.array([p["drag_apr"] for p in sweep], dtype=float)
    aprs = np.array([p["net_apr"] for p in sweep], dtype=float)
    if len(drags) < 2:
        raise ValueError("sweep needs at least two points")
    for i in range(len(drags) - 1):
        lo, hi = aprs[i], aprs[i + 1]
        if (lo - target_apr) * (hi - target_apr) <= 0 and lo != hi:
            frac = (target_apr - lo) / (hi - lo)
            return {"drag_apr": float(drags[i]
                                      + frac * (drags[i + 1] - drags[i])),
                    "extrapolated": False}
    # outside the grid: extrapolate from the nearest end segment
    i = 0 if target_apr > max(aprs[0], aprs[-1]) else len(drags) - 2
    slope = (aprs[i + 1] - aprs[i]) / (drags[i + 1] - drags[i])
    return {"drag_apr": float(drags[i]
                              + (target_apr - aprs[i]) / slope),
            "extrapolated": True}


def affine_check(sweep):
    """Verify net APR is affine in drag with slope -1."""
    drags = np.array([p["drag_apr"] for p in sweep], dtype=float)
    aprs = np.array([p["net_apr"] for p in sweep], dtype=float)
    slopes = np.diff(aprs) / np.diff(drags)
    return {"slopes": [float(s) for s in slopes],
            "max_abs_slope_plus_one": float(np.max(np.abs(slopes + 1.0))),
            "is_affine_slope_minus_one": bool(
                np.allclose(slopes, -1.0, atol=1e-9))}


def evaluate_gate(sweep):
    """Pre-registered gate: APR at 3%/yr drag >= 4.5%."""
    at_gate_drag = [p["net_apr"] for p in sweep
                    if abs(p["drag_apr"] - R.GATE_DRAG_APR) < 1e-12]
    apr = at_gate_drag[0] if at_gate_drag else None
    passes = bool(apr is not None and apr >= R.GATE_MIN_APR)
    return {"net_apr_at_gate_drag": apr, "gate_drag_apr": R.GATE_DRAG_APR,
            "min_apr": R.GATE_MIN_APR, "passes": passes}


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    years = len(t) / R.HOURS_PER_YEAR
    basket_funding = float(rates.mean(axis=1).sum()
                           * R.TOTAL_NOTIONAL_USD)
    sweep = drag_sweep(basket_funding, years=years)
    taker_sweep = drag_sweep(basket_funding,
                             round_trip_bp=R.TAKER_ROUND_TRIP_BP,
                             years=years)
    rows = [{"drag_apr": p["drag_apr"], "net_apr": p["net_apr"],
             "taker_11bp_net_apr": q["net_apr"]}
            for p, q in zip(sweep, taker_sweep)]
    per_coin = {}
    for j, coin in enumerate(R.COINS):
        coin_funding = float(rates[:, j].sum()
                             * R.NOTIONAL_PER_COIN_USD)
        coin_sweep = drag_sweep(coin_funding,
                                notional=R.NOTIONAL_PER_COIN_USD,
                                years=years)
        per_coin[coin] = {
            "funding_income_usd": coin_funding,
            "net_apr_at_assumed_drag": float(net_apr(
                coin_funding, R.SPOT_DRAG_APR,
                notional=R.NOTIONAL_PER_COIN_USD, years=years)),
            "breakeven_drag_vs_gate": breakeven_drag(
                coin_sweep, R.GATE_MIN_APR),
            "breakeven_drag_vs_zero": breakeven_drag(coin_sweep, 0.0),
        }
    gate = evaluate_gate(sweep)
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms": R.WINDOW_END_MS},
        "hours": int(len(t)),
        "years": years,
        "notional_per_coin_usd": R.NOTIONAL_PER_COIN_USD,
        "total_notional_usd": R.TOTAL_NOTIONAL_USD,
        "basket_funding_income_usd": basket_funding,
        "sweep": rows,
        "affine_check": affine_check(sweep),
        "breakeven_drag_vs_gate": breakeven_drag(sweep, R.GATE_MIN_APR),
        "breakeven_drag_vs_zero": breakeven_drag(sweep, 0.0),
        "per_coin": per_coin,
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
    }


def summary_lines(res):
    lines = []
    for row in res["sweep"]:
        lines.append(
            f"drag={100 * row['drag_apr']:.1f}%/yr: "
            f"net APR={100 * row['net_apr']:.2f}% "
            f"(taker 11bp {100 * row['taker_11bp_net_apr']:.2f}%)")
    for label, key in (("gate 4.5%", "breakeven_drag_vs_gate"),
                       ("zero", "breakeven_drag_vs_zero")):
        be = res[key]
        lines.append(
            f"breakeven drag vs {label}: "
            f"{100 * be['drag_apr']:.2f}%/yr"
            + (" (extrapolated)" if be["extrapolated"] else ""))
    for coin, c in res["per_coin"].items():
        lines.append(
            f"{coin}: funding=${c['funding_income_usd']:,.2f} "
            f"APR@2% drag={100 * c['net_apr_at_assumed_drag']:.2f}% "
            f"breakeven-vs-gate drag="
            f"{100 * c['breakeven_drag_vs_gate']['drag_apr']:.2f}%/yr")
    return lines
