"""Carry stress core (batch 63): fragility audit of batch 62's
carry_deployment basket (5.18% net APR after 2% spot drag).

Reuses carry_deployment's loader/constants (import, not copy).
Funding window is stated explicitly: the batch-62 window
[1773525600000, 1796997600000); the funding cache ends
2026-12-11 13:00 UTC, ~1 day stale vs the Dec-12 candle window —
windows are not silently mixed, and same-window replication of
5.18% should be near-exact.

Scenarios (pre-registered in CALIBRATION.md): funding x0.5 / x0,
sign-flip episodes (positive-hours-only, best-30d window flip,
full flip), spot drag 2%/5%, exit/rotation cost shocks (monthly/
weekly extra round trips, taker-exit repricing), first/second
half regime split. Gate: PASS only if stressed (funding x0.5 +
5% drag) basket APR > 0 AND unstressed replicates 5.18% +-0.25pp.
Paper only.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from strategies.carry_deployment import risk as CR
from strategies.carry_deployment.deployment import FUNDING_DIR, load_funding

COINS = CR.COINS
START_MS = CR.WINDOW_START_MS
END_MS = CR.WINDOW_END_MS  # exclusive; funding through 2026-12-11 13:00Z
NOTIONAL = CR.NOTIONAL_USD
ROUND_TRIP_BP = CR.ROUND_TRIP_BP
HOURS_PER_YEAR = CR.HOURS_PER_YEAR
BATCH62_BASKET_APR_PCT = 5.18
REPLICATION_TOL_PP = 0.25

__all__ = ["COINS", "START_MS", "END_MS", "scenario_apr", "basket_series",
           "coin_series", "flip_positive_only", "flip_best_window",
           "run_stress", "evaluate_gate"]


def _windowed(t, r, start=START_MS, end=END_MS):
    t, r = np.asarray(t, np.int64), np.asarray(r, float)
    m = (t >= start) & (t < end)
    return t[m], r[m]


def coin_series(coin, funding_dir=FUNDING_DIR):
    return _windowed(*load_funding(coin, funding_dir))


def basket_series(funding_dir=FUNDING_DIR):
    """Equal-weight mean funding on common in-window timestamps."""
    frames = []
    for c in COINS:
        t, r = coin_series(c, funding_dir)
        frames.append(pd.Series(r, index=t, name=c))
    joined = pd.concat(frames, axis=1, join="inner").sort_index()
    return joined.index.to_numpy(np.int64), joined.mean(axis=1).to_numpy(float)


def scenario_apr(rates, years, drag_pct=2.0, extra_rt_count=0.0,
                 extra_bp=0.0, notional=NOTIONAL) -> dict:
    """Net APR for a funding-rate path under drag + extra costs.

    Base cost: one 11bp round trip (batch 62). extra_rt_count adds
    that many further 11bp round trips (rotation); extra_bp adds a
    one-off bp charge (taker-exit repricing).
    """
    r = np.asarray(rates, float)
    gross = notional * r.sum()
    costs = notional * (ROUND_TRIP_BP * (1.0 + extra_rt_count)
                        + extra_bp) / 10_000.0
    drag = notional * drag_pct / 100.0 * years
    net = gross - costs - drag
    return {"gross_funding_usd": float(gross), "costs_usd": float(costs),
            "drag_usd": float(drag), "net_usd": float(net),
            "net_apr_pct": float(net / notional / years * 100.0) if years else 0.0,
            "gross_apr_pct": float(gross / notional / years * 100.0) if years else 0.0}


def flip_positive_only(rates):
    """Adverse bound: positive funding hours become payments."""
    r = np.asarray(rates, float)
    return np.where(r > 0, -r, r)


def flip_best_window(rates, window=720):
    """Flip sign inside the best rolling-`window`h funding episode."""
    r = np.asarray(rates, float).copy()
    if len(r) < window:
        return r, None
    cs = np.concatenate([[0.0], np.cumsum(r)])
    i = int(np.argmax(cs[window:] - cs[:-window]))
    r[i:i + window] = -r[i:i + window]
    return r, i


def _scenarios(t, r, years):
    months = years * 12.0
    weeks = years * 52.0
    flipped_best, best_i = flip_best_window(r)
    return {
        "base_drag2": scenario_apr(r, years, 2.0),
        "base_drag5": scenario_apr(r, years, 5.0),
        "funding_half_drag2": scenario_apr(0.5 * r, years, 2.0),
        "funding_half_drag5_gate": scenario_apr(0.5 * r, years, 5.0),
        "funding_zero_drag2": scenario_apr(0.0 * r, years, 2.0),
        "flip_positive_only_drag2": scenario_apr(flip_positive_only(r), years, 2.0),
        "flip_best_30d_drag2": {**scenario_apr(flipped_best, years, 2.0),
                                "best_30d_start_idx": best_i},
        "flip_full_drag2": scenario_apr(-r, years, 2.0),
        "rotation_monthly_drag2": scenario_apr(r, years, 2.0, extra_rt_count=months),
        "rotation_weekly_drag2": scenario_apr(r, years, 2.0, extra_rt_count=weeks),
        "taker_exit_shock_drag2": scenario_apr(r, years, 2.0, extra_bp=ROUND_TRIP_BP),
    }


def _half_split(t, r):
    mid = (START_MS + END_MS) // 2
    out = {}
    for label, m in (("first_half", t < mid), ("second_half", t >= mid)):
        years = ((mid - START_MS) if label == "first_half"
                 else (END_MS - mid)) / CR.HOUR_MS / HOURS_PER_YEAR
        out[label] = {"hours": int(m.sum()), **scenario_apr(r[m], years, 2.0)}
    return out


def evaluate_gate(basket_scenarios: dict) -> dict:
    stressed = basket_scenarios["funding_half_drag5_gate"]["net_apr_pct"]
    base = basket_scenarios["base_drag2"]["net_apr_pct"]
    return {
        "stressed_apr_pct": stressed,
        "stressed_apr_gt_0": bool(stressed > 0),
        "unstressed_apr_pct": base,
        "replication_delta_pp": float(base - BATCH62_BASKET_APR_PCT),
        "replicates_within_tol": bool(
            abs(base - BATCH62_BASKET_APR_PCT) <= REPLICATION_TOL_PP),
        "passes": bool(stressed > 0
                       and abs(base - BATCH62_BASKET_APR_PCT) <= REPLICATION_TOL_PP),
    }


def run_stress(funding_dir=FUNDING_DIR) -> dict:
    years = (END_MS - START_MS) / CR.HOUR_MS / HOURS_PER_YEAR
    per_coin, halves = {}, {}
    for c in COINS:
        t, r = coin_series(c, funding_dir)
        per_coin[c] = {"hours": int(len(r)), "scenarios": _scenarios(t, r, years)}
        halves[c] = _half_split(t, r)
    t, r = basket_series(funding_dir)
    basket = {"hours": int(len(r)), "scenarios": _scenarios(t, r, years)}
    halves["BASKET"] = _half_split(t, r)
    gate = evaluate_gate(basket["scenarios"])
    return {
        "window": {"start_ms": START_MS, "end_ms_exclusive": END_MS,
                   "note": "batch-62 funding window; cache ends 2026-12-11 "
                           "13:00 UTC, ~1d stale vs Dec-12 candle window; "
                           "windows not mixed",
                   "years": years},
        "cost_model": {"round_trip_bp_once": ROUND_TRIP_BP,
                       "notional_usd": NOTIONAL,
                       "detail": "batch-62 maker both-legs 11bp RT once; "
                                 "rotation adds 11bp per extra RT"},
        "per_coin": per_coin, "basket": basket, "half_split_drag2": halves,
        "gate": gate, "verdict": "PASS" if gate["passes"] else "FAIL",
        "caveats": [
            "Upper bound inherited from batch 62: spot basis PnL, maker "
            "non-fill, ADL, downtime unmodelled.",
            "APR on $10k notional, not total capital (spot+margin).",
            "Haircuts stress one realised path; not a forward distribution.",
        ],
    }
