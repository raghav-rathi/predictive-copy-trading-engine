"""Rebalance/rotation frequency sweep for always-on carry (batch 64).

Never-rotate = carry_deployment equal-weight basket (mean funding,
11bp RT once, spot-drag scenarios). Rotation books hold the basket
for the first 168h, then rotate the whole book into the coin with
highest trailing-168h mean funding, every 720h / 168h / 24h, each
rotation charged 11bp RT on rotated notional (0 if unchanged, 2/3
leaving the basket, 1.0 coin-to-coin). Funding window
[1773525600000, 1797170400000) stated explicitly; batch-62 baseline
(5.18% APR after 2% drag on its window) replicated first.

Gate (CALIBRATION.md): PASS only if some frequency beats
never-rotate net APR by >0.5pp after costs at 2% spot drag.
Upper-bound accounting inherited (spot basis/non-fill/ADL
unmodelled); APR on $10k notional. Paper only.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from strategies.carry_deployment.deployment import FUNDING_DIR, load_funding
from strategies.carry_rebalance_sweep import risk as R

__all__ = ["load_aligned", "baseline_replication", "simulate",
           "evaluate_gate", "run_sweep"]


def _iso(t_ms: int) -> str:
    return datetime.fromtimestamp(t_ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def load_aligned(start_ms=R.WINDOW_START_MS, end_ms=R.WINDOW_END_MS,
                 funding_dir=FUNDING_DIR):
    """(timestamps, rates[n_hours, n_coins]) on common in-window hours."""
    frames = []
    for c in R.COINS:
        t, r = load_funding(c, funding_dir)
        m = (t >= start_ms) & (t < end_ms)
        frames.append(pd.Series(r[m], index=t[m], name=c))
    joined = pd.concat(frames, axis=1, join="inner").sort_index()
    return (joined.index.to_numpy(np.int64),
            joined[list(R.COINS)].to_numpy(float))


def _apr(net_usd: float, years: float) -> float:
    return net_usd / R.NOTIONAL_USD / years * 100.0 if years else 0.0


def _book_metrics(hourly_funding_usd, rotation_cost_usd, years):
    """Net APR per drag scenario + hourly stats at gate drag."""
    gross = float(hourly_funding_usd.sum())
    entry_exit = R.NOTIONAL_USD * R.ROUND_TRIP_BP / 10_000.0
    scenarios = {}
    for drag in R.SPOT_DRAG_APR_PCT:
        net = gross - entry_exit - rotation_cost_usd \
            - R.NOTIONAL_USD * drag / 100.0 * years
        scenarios[f"drag_{drag:g}pct"] = {
            "spot_drag_apr_pct": drag, "net_usd": float(net),
            "net_apr_pct": _apr(net, years)}
    hourly_net = hourly_funding_usd - R.NOTIONAL_USD \
        * R.GATE_SPOT_DRAG_APR_PCT / 100.0 / R.HOURS_PER_YEAR
    cum = np.concatenate([[0.0], np.cumsum(hourly_net)]) \
        - entry_exit - rotation_cost_usd
    sd = float(hourly_net.std(ddof=1)) if len(hourly_net) > 1 else 0.0
    return {
        "gross_funding_usd": gross,
        "gross_apr_pct": _apr(gross, years),
        "entry_exit_cost_usd": entry_exit,
        "rotation_cost_usd": float(rotation_cost_usd),
        "scenarios": scenarios,
        "hourly_net_at_gate_drag": {
            "expectancy_usd_per_day": float(hourly_net.mean() * 24),
            "positive_hour_share": float((hourly_net > 0).mean()),
            "sharpe_annualised": float(hourly_net.mean() / sd
                                       * math.sqrt(R.HOURS_PER_YEAR))
            if sd > 0 else 0.0,
            "max_dd_usd": float((cum - np.maximum.accumulate(cum)).min()),
        },
    }


def baseline_replication(funding_dir=FUNDING_DIR) -> dict:
    """Equal-weight basket on batch-62 window; target 5.18% @2% drag."""
    t, rates = load_aligned(R.WINDOW_START_MS, R.BASELINE_END_MS, funding_dir)
    years = (R.BASELINE_END_MS - R.WINDOW_START_MS) / R.HOUR_MS \
        / R.HOURS_PER_YEAR
    m = _book_metrics(R.NOTIONAL_USD * rates.mean(axis=1), 0.0, years)
    apr = m["scenarios"]["drag_2pct"]["net_apr_pct"]
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms_exclusive": R.BASELINE_END_MS,
                       "start": _iso(R.WINDOW_START_MS),
                       "end_exclusive": _iso(R.BASELINE_END_MS),
                       "hours": int(len(t))},
            "basket_net_apr_drag2_pct": apr,
            "batch62_target_pct": R.BATCH62_BASKET_APR_PCT,
            "delta_pp": apr - R.BATCH62_BASKET_APR_PCT, **m}


def simulate(timestamps, rates, period_h) -> dict:
    """One book: period_h None = never-rotate basket, else rotation.

    rates: [n_hours, n_coins] hourly funding. Rotation decisions at
    hour index LOOKBACK_H, then every period_h hours, using the
    trailing LOOKBACK_H hours strictly before that hour; the chosen
    coin earns funding from that hour on. Returns hourly funding
    path, rotation ledger summary, occupancy.
    """
    t = np.asarray(timestamps, np.int64)
    r = np.asarray(rates, float)
    n, n_coins = r.shape
    basket = r.mean(axis=1)
    if period_h is None:
        return {"hourly_rate": basket, "rotations": 0, "switches": 0,
                "rotated_fraction_sum": 0.0,
                "occupancy": {c: 1.0 / n_coins for c in R.COINS},
                "basket_hours_share": 1.0}
    hourly = basket.copy()
    # Trailing-lookback mean ending just before hour i.
    cs = np.concatenate([np.zeros((1, n_coins)), np.cumsum(r, axis=0)])
    current = None  # None = equal-weight basket
    rotations = switches = 0
    rotated_sum = 0.0
    held_hours = {c: 0 for c in R.COINS}
    basket_hours = 0
    next_decision = R.LOOKBACK_H
    for i in range(n):
        if i == next_decision and i < n:
            trailing = (cs[i] - cs[i - R.LOOKBACK_H]) / R.LOOKBACK_H
            target = int(np.argmax(trailing))  # ties: first coin
            rotations += 1
            if current is None:
                frac = 1.0 - 1.0 / n_coins
            elif target != current:
                frac = 1.0
            else:
                frac = 0.0
            if frac > 0:
                switches += 1
                rotated_sum += frac
            current = target
            next_decision += period_h
        if current is None:
            basket_hours += 1
        else:
            hourly[i] = r[i, current]
            held_hours[R.COINS[current]] += 1
    return {"hourly_rate": hourly, "rotations": rotations,
            "switches": switches, "rotated_fraction_sum": rotated_sum,
            "occupancy": {c: held_hours[c] / n for c in R.COINS},
            "basket_hours_share": basket_hours / n}


def evaluate_gate(books: dict) -> dict:
    """PASS iff best rotation beats never by >0.5pp @2% drag."""
    never = books["never"]["scenarios"]["drag_2pct"]["net_apr_pct"]
    uplifts = {k: v["scenarios"]["drag_2pct"]["net_apr_pct"] - never
               for k, v in books.items() if k != "never"}
    best = max(uplifts, key=uplifts.get) if uplifts else None
    return {"never_net_apr_drag2_pct": never,
            "uplift_pp_vs_never": uplifts,
            "best_frequency": best,
            "best_uplift_pp": uplifts[best] if best else 0.0,
            "passes": bool(best and uplifts[best] > R.GATE_MIN_UPLIFT_PP)}


def run_sweep(funding_dir=FUNDING_DIR) -> dict:
    t, rates = load_aligned(funding_dir=funding_dir)
    years = (R.WINDOW_END_MS - R.WINDOW_START_MS) / R.HOUR_MS \
        / R.HOURS_PER_YEAR
    books = {}
    for name, period in R.FREQUENCIES.items():
        sim = simulate(t, rates, period)
        rot_cost = R.NOTIONAL_USD * R.ROUND_TRIP_BP / 10_000.0 \
            * sim.pop("rotated_fraction_sum")
        hourly_usd = R.NOTIONAL_USD * sim.pop("hourly_rate")
        books[name] = {"period_hours": period, **sim,
                       "rotated_fraction_sum": rot_cost
                       / (R.NOTIONAL_USD * R.ROUND_TRIP_BP / 10_000.0),
                       **_book_metrics(hourly_usd, rot_cost, years)}
    gate = evaluate_gate(books)
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms_exclusive": R.WINDOW_END_MS,
                   "start": _iso(R.WINDOW_START_MS),
                   "end_exclusive": _iso(R.WINDOW_END_MS),
                   "hours": int(len(t)), "years": years},
        "cost_model": {
            "round_trip_bp": R.ROUND_TRIP_BP,
            "detail": "maker both legs 11bp RT once entry+exit; each "
                      "rotation 11bp on rotated notional (2/3 leaving "
                      "basket, 1.0 coin-to-coin, 0 if unchanged)",
            "spot_drag_scenarios_apr_pct": list(R.SPOT_DRAG_APR_PCT),
            "notional_usd": R.NOTIONAL_USD,
            "lookback_hours": R.LOOKBACK_H},
        "baseline_replication_batch62": baseline_replication(funding_dir),
        "books": books, "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
        "caveats": [
            "Upper bound inherited from carry_deployment: spot basis "
            "PnL, maker non-fill, ADL, downtime unmodelled.",
            "APR on $10k notional, not total capital (spot+margin).",
            "Rotation concentrates the whole book in one coin; basis/"
            "liquidation risk of that coin is not diversified away.",
            "One window, in-sample rule; trailing-7d pick may just be "
            "a HYPE-regime proxy. Not forward evidence.",
        ],
    }
