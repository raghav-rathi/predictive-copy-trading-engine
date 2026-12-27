"""Always-on vs smoothed-gated basket carry (batch 78).

$10k notional per coin ($30k basket), delta-neutral funding
carry: long spot / short perp, funding income on notional,
2%/yr spot drag while deployed, round-trip cost per entry+
exit (9bp maker-haircut primary, 11bp taker sensitivity).

Always-on: deployed the whole window, one round trip.
Gated: enter the basket at hour t when the trailing-72h mean
basket funding over hours < t is >= 1.25e-5/hr; minimum hold
168h; exit before hour t when held >= 168h and the trailing
mean is < 0. A position still open at window end is closed
there and charged its round trip. Entry hour earns that
hour's funding; exit hour does not. Spot drag accrues only
while deployed. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_always_on_vs_gated import risk as R
from strategies.carry_always_on_vs_gated.funding_loader import load_aligned

__all__ = ["trailing_mean", "gated_schedule", "book_stats",
           "run_audit", "summary_lines"]


def trailing_mean(rates, window=R.TRAILING_HOURS):
    """Causal trailing mean: out[i] = mean(rates[i-window:i])."""
    rates = np.asarray(rates, dtype=float)
    out = np.full(len(rates), np.nan)
    if len(rates) > window:
        csum = np.concatenate([[0.0], np.cumsum(rates)])
        out[window:] = ((csum[window:len(rates)]
                         - csum[:len(rates) - window]) / window)
    return out


def gated_schedule(basket_rates, trailing=R.TRAILING_HOURS,
                   entry=R.ENTRY_GATE_RATE, exit_rate=R.EXIT_GATE_RATE,
                   min_hold=R.MIN_HOLD_HOURS):
    """(deployed bool mask, round_trips, trades list).

    trades: (entry_idx, exit_idx_exclusive) hour-index pairs.
    """
    basket_rates = np.asarray(basket_rates, dtype=float)
    tm = trailing_mean(basket_rates, trailing)
    deployed = np.zeros(len(basket_rates), dtype=bool)
    trades, entry_idx = [], None
    for i in range(len(basket_rates)):
        if entry_idx is None:
            if not np.isnan(tm[i]) and tm[i] >= entry * (1 - 1e-9):  # float tol.
                entry_idx = i
        elif (i - entry_idx >= min_hold
              and not np.isnan(tm[i]) and tm[i] < exit_rate):
            trades.append((entry_idx, i))
            entry_idx = None
            # re-entry is evaluated from the next hour; the exit
            # hour itself is not deployed
            continue
        if entry_idx is not None:
            deployed[i] = True
    if entry_idx is not None:
        trades.append((entry_idx, len(basket_rates)))
    return deployed, len(trades), trades


def book_stats(basket_rates, deployed, round_trips,
               round_trip_bp=R.ROUND_TRIP_BP,
               notional=R.TOTAL_NOTIONAL_USD):
    """Net carry accounting for one deployed-hours mask."""
    basket_rates = np.asarray(basket_rates, dtype=float)
    deployed = np.asarray(deployed, dtype=bool)
    n = len(basket_rates)
    dep_hours = int(deployed.sum())
    window_years = n / R.HOURS_PER_YEAR
    funding_usd = float((basket_rates[deployed] * notional).sum())
    drag_usd = float(R.SPOT_DRAG_APR * notional
                     * dep_hours / R.HOURS_PER_YEAR)
    fees_usd = float(round_trips * round_trip_bp * 1e-4 * notional)
    net_usd = funding_usd - drag_usd - fees_usd
    return {
        "deployed_hours": dep_hours,
        "deployed_share": dep_hours / n if n else None,
        "round_trips": int(round_trips),
        "funding_income_usd": funding_usd,
        "spot_drag_usd": drag_usd,
        "fees_usd": fees_usd,
        "net_usd": net_usd,
        "net_apr_total_capital": (net_usd / (notional * window_years)
                                  if window_years else None),
        "net_apr_deployed_capital_time": (
            net_usd / (notional * dep_hours / R.HOURS_PER_YEAR)
            if dep_hours else None),
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    basket = rates.mean(axis=1)
    always_mask = np.ones(len(basket), dtype=bool)
    gated_mask, gated_rts, trades = gated_schedule(basket)
    books = {}
    for label, bp in (("maker_haircut_9bp", R.ROUND_TRIP_BP),
                      ("taker_11bp", R.TAKER_ROUND_TRIP_BP)):
        books[label] = {
            "always_on": book_stats(basket, always_mask, 1, bp),
            "gated": book_stats(basket, gated_mask, gated_rts, bp),
        }
    apr = books["maker_haircut_9bp"]["always_on"]["net_apr_total_capital"]
    passes = bool(apr is not None and apr >= R.GATE_MIN_ALWAYS_ON_APR)
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms": R.WINDOW_END_MS},
        "hours": int(len(t)),
        "notional_per_coin_usd": R.NOTIONAL_PER_COIN_USD,
        "total_notional_usd": R.TOTAL_NOTIONAL_USD,
        "gated_trades": [{"entry_idx": int(a), "exit_idx_exclusive": int(b),
                          "entry_t_ms": int(t[a]),
                          "hold_hours": int(b - a)} for a, b in trades],
        "books": books,
        "gate": {"always_on_net_apr_total_capital": apr,
                 "min_apr": R.GATE_MIN_ALWAYS_ON_APR,
                 "passes": passes},
        "verdict": "PASS" if passes else "FAIL",
    }


def _line(label, s):
    dep = s["net_apr_deployed_capital_time"]
    return (f"{label}: net=${s['net_usd']:,.2f} "
            f"(funding ${s['funding_income_usd']:,.2f} - drag "
            f"${s['spot_drag_usd']:,.2f} - fees ${s['fees_usd']:,.2f}) "
            f"APR total-capital={100 * s['net_apr_total_capital']:.2f}% "
            f"APR deployed={100 * dep:.2f}% " if dep is not None else
            f"{label}: net=${s['net_usd']:,.2f} deployed=0h ") + (
            f"deployed={s['deployed_share']:.1%} "
            f"({s['deployed_hours']}h) round_trips={s['round_trips']}")


def summary_lines(res):
    lines = []
    for label in ("maker_haircut_9bp", "taker_11bp"):
        lines.append(_line(f"{label} always-on",
                           res["books"][label]["always_on"]))
        lines.append(_line(f"{label} gated",
                           res["books"][label]["gated"]))
    return lines
