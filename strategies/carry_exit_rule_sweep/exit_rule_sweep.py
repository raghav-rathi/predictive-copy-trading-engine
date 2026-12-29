"""Exit-rule sweep for always-on basket carry (batch 80).

$30k equal-weight basket (BTC/ETH/HYPE), delta-neutral
funding carry. Baseline stays in for the whole window; exit
rules step out when the trailing-24h mean basket funding has
been negative for k consecutive daily checkpoints (k=1,3,7)
and step back in at the first checkpoint where it is positive
again. Funding and 2%/yr spot drag accrue only while in
market; APR annualises on the full $30k over the full window.
Each exit/re-entry transition costs half a 9bp round trip
(maker-haircut primary), so a full cycle costs 9bp and
always-on costs exactly one round trip. Batch 69 found
funding sign flips ~2.3x/day, so churn is the risk measured.
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_exit_rule_sweep import risk as R
from strategies.carry_exit_rule_sweep.funding_loader import load_aligned

__all__ = ["trailing_day_means", "simulate_exit_rule",
           "evaluate_gate", "run_audit", "summary_lines"]


def trailing_day_means(basket_rates, day_hours=R.DAY_HOURS):
    """(checkpoint_idx, trailing mean) at each daily checkpoint.

    Checkpoint at hour idx (day_hours, 2*day_hours, ... < n)
    uses rates[idx-day_hours:idx] — strictly past hours.
    """
    basket_rates = np.asarray(basket_rates, dtype=float)
    if day_hours <= 0:
        raise ValueError("day_hours must be positive")
    idx = np.arange(day_hours, len(basket_rates), day_hours)
    if len(idx) == 0:
        return idx, np.empty(0, dtype=float)
    csum = np.concatenate([[0.0], np.cumsum(basket_rates)])
    means = (csum[idx] - csum[idx - day_hours]) / day_hours
    return idx, means


def simulate_exit_rule(basket_rates, k=None, day_hours=R.DAY_HOURS,
                       round_trip_bp=R.ROUND_TRIP_BP,
                       drag_apr=R.SPOT_DRAG_APR,
                       notional=R.TOTAL_NOTIONAL_USD,
                       bp_per_transition=None):
    """Simulate one exit rule (k=None means always-on).

    Starts in market at hour 0. At each daily checkpoint: if
    in and the trailing-24h mean has been < 0 for k consecutive
    checkpoints, exit from that hour; if out and the trailing
    mean is > 0, re-enter from that hour. Costs: initial entry
    and final exit (if still in) at half a round trip each,
    every exit/re-entry transition at half a round trip
    (override with bp_per_transition for sensitivity).
    """
    basket_rates = np.asarray(basket_rates, dtype=float)
    n_hours = len(basket_rates)
    if k is not None and k <= 0:
        raise ValueError("k must be positive or None")
    half_bp = round_trip_bp / 2.0
    trans_bp = half_bp if bp_per_transition is None \
        else bp_per_transition
    in_market = np.zeros(n_hours, dtype=bool)
    transitions = []
    if k is None:
        in_market[:] = True
    else:
        checkpoints, means = trailing_day_means(basket_rates,
                                                day_hours)
        state_in = True
        neg_streak = 0
        seg_start = 0
        for idx, mean in zip(checkpoints.tolist(), means.tolist()):
            if state_in:
                neg_streak = neg_streak + 1 if mean < 0 else 0
                if neg_streak >= k:
                    in_market[seg_start:idx] = True
                    transitions.append({"hour_idx": int(idx),
                                        "type": "exit"})
                    state_in = False
                    neg_streak = 0
            elif mean > 0:
                seg_start = idx
                transitions.append({"hour_idx": int(idx),
                                    "type": "reentry"})
                state_in = True
                neg_streak = 0
        if state_in:
            in_market[seg_start:] = True
    hours_in = int(in_market.sum())
    years = n_hours / R.HOURS_PER_YEAR
    funding_usd = float(basket_rates[in_market].sum() * notional)
    drag_usd = drag_apr * notional * (hours_in / R.HOURS_PER_YEAR)
    n_exits = sum(1 for t in transitions if t["type"] == "exit")
    n_reentries = len(transitions) - n_exits
    ended_in = bool(n_hours and in_market[-1])
    cost_usd = (half_bp * 1e-4 * notional               # entry
                + len(transitions) * trans_bp * 1e-4 * notional
                + (half_bp * 1e-4 * notional if ended_in else 0.0))
    denom = notional * years
    return {
        "k": k,
        "funding_usd": funding_usd,
        "gross_apr": funding_usd / denom,
        "drag_usd": float(drag_usd),
        "cost_usd": float(cost_usd),
        "net_apr": (funding_usd - drag_usd - cost_usd) / denom,
        "hours_in_market": hours_in,
        "time_in_market_frac": hours_in / n_hours if n_hours else 0.0,
        "n_exits": n_exits,
        "n_reentries": n_reentries,
        "round_trips": n_reentries,
        "ended_in_market": ended_in,
        "transitions": transitions,
    }


def evaluate_gate(rules):
    """Pre-registered gate (CALIBRATION.md).

    PASS iff any exit rule beats always-on net APR by > 0.25pp.
    """
    base = rules["always_on"]["net_apr"]
    contenders = {key: v["net_apr"] for key, v in rules.items()
                  if key != "always_on"}
    best_rule = max(contenders, key=contenders.get)
    edge = contenders[best_rule] - base
    return {"always_on_net_apr": base,
            "best_exit_rule": best_rule,
            "best_exit_net_apr": contenders[best_rule],
            "edge_apr": edge,
            "min_edge_apr_exclusive": R.GATE_MIN_EDGE_APR,
            "passes": bool(edge > R.GATE_MIN_EDGE_APR)}


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    basket = rates.mean(axis=1)
    rules = {}
    for key, k in [("always_on", None)] + \
            [(f"exit_k{k}", k) for k in R.EXIT_KS]:
        res = simulate_exit_rule(basket, k)
        taker = simulate_exit_rule(
            basket, k, round_trip_bp=R.TAKER_ROUND_TRIP_BP)
        harsh = simulate_exit_rule(
            basket, k, bp_per_transition=R.ROUND_TRIP_BP)
        rules[key] = {
            **res,
            "taker_11bp_net_apr": taker["net_apr"],
            "bp9_per_transition_net_apr": harsh["net_apr"],
        }
    gate = evaluate_gate(rules)
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms": R.WINDOW_END_MS},
        "hours": int(len(t)),
        "coins": list(R.COINS),
        "total_notional_usd": R.TOTAL_NOTIONAL_USD,
        "spot_drag_apr": R.SPOT_DRAG_APR,
        "round_trip_bp": R.ROUND_TRIP_BP,
        "exit_ks": list(R.EXIT_KS),
        "rules": rules,
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
    }


def summary_lines(res):
    lines = []
    for key, r in res["rules"].items():
        lines.append(
            f"{key}: gross APR={100 * r['gross_apr']:.2f}% "
            f"net APR={100 * r['net_apr']:.2f}% "
            f"(taker 11bp {100 * r['taker_11bp_net_apr']:.2f}%, "
            f"9bp/transition "
            f"{100 * r['bp9_per_transition_net_apr']:.2f}%) "
            f"funding=${r['funding_usd']:,.0f} "
            f"drag=${r['drag_usd']:,.0f} costs=${r['cost_usd']:,.0f} "
            f"round_trips={r['round_trips']} exits={r['n_exits']} "
            f"reentries={r['n_reentries']} "
            f"time_in_market={r['time_in_market_frac']:.1%}")
    g = res["gate"]
    lines.append(
        f"best exit rule {g['best_exit_rule']} edge over always-on "
        f"= {100 * g['edge_apr']:+.2f}pp "
        f"(gate > {100 * g['min_edge_apr_exclusive']:.2f}pp)")
    return lines
