"""Basket-weighting sweep for always-on funding carry (batch 80).

$30k basket (BTC/ETH/HYPE), delta-neutral funding carry:
long spot / short perp, funding income on weighted notional,
2%/yr spot drag while deployed (always), one entry+exit
round trip, and 9bp charged on rebalancing turnover
(maker-haircut primary, 11bp taker sensitivity).

Three weightings: equal, trailing-30d funding-proportional
(floored at 0, renormalized), inverse trailing-30d funding
volatility. Tilts rebalance monthly (every 720h) from the
trailing 720h only — no lookahead; the first month is
equal-weight for every scheme. Gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_basket_weighting_sweep import risk as R
from strategies.carry_basket_weighting_sweep.funding_loader import load_aligned

__all__ = ["equal_weights", "funding_proportional_weights",
           "inverse_volatility_weights", "weight_schedule",
           "evaluate_scheme", "evaluate_gate", "run_audit",
           "summary_lines"]


def equal_weights(n_coins):
    if n_coins <= 0:
        raise ValueError("n_coins must be positive")
    return np.full(n_coins, 1.0 / n_coins)


def funding_proportional_weights(trailing_rates):
    """Weights ∝ trailing mean funding, floored at 0.

    Falls back to equal weight when every coin's trailing mean
    is <= 0 (nothing worth tilting toward).
    """
    trailing_rates = np.asarray(trailing_rates, dtype=float)
    means = trailing_rates.mean(axis=0)
    floored = np.maximum(means, 0.0)
    total = floored.sum()
    if total <= 0.0:
        return equal_weights(len(means))
    return floored / total


def inverse_volatility_weights(trailing_rates):
    """Weights ∝ 1 / trailing std of hourly funding (ddof=1).

    A zero-variance coin would take infinite weight; std is
    floored at 1e-12 so the degenerate case stays finite.
    """
    trailing_rates = np.asarray(trailing_rates, dtype=float)
    if len(trailing_rates) < 2:
        return equal_weights(trailing_rates.shape[1])
    stds = trailing_rates.std(axis=0, ddof=1)
    inv = 1.0 / np.maximum(stds, 1e-12)
    return inv / inv.sum()


_SCHEME_FUNCS = {
    "funding_proportional": funding_proportional_weights,
    "inverse_volatility": inverse_volatility_weights,
}


def weight_schedule(rates, scheme, rebalance_hours=R.REBALANCE_HOURS,
                    lookback_hours=R.LOOKBACK_HOURS):
    """(weights[n_hours, n_coins], rebalance records).

    Equal weight until the first rebalance at hour
    `rebalance_hours`; each rebalance sets weights from the
    trailing `lookback_hours` ending at that hour (exclusive),
    so no future funding is ever used. Each record carries the
    hour index, new weights, and one-way turnover
    (0.5 * sum |w_new - w_old|, fraction of basket moved).
    """
    rates = np.asarray(rates, dtype=float)
    n_hours, n_coins = rates.shape
    if scheme != "equal" and scheme not in _SCHEME_FUNCS:
        raise ValueError(f"unknown scheme: {scheme}")
    if rebalance_hours <= 0 or lookback_hours <= 0:
        raise ValueError("rebalance and lookback must be positive")
    weights = np.tile(equal_weights(n_coins), (n_hours, 1))
    records = []
    if scheme == "equal":
        return weights, records
    func = _SCHEME_FUNCS[scheme]
    current = equal_weights(n_coins)
    for idx in range(rebalance_hours, n_hours, rebalance_hours):
        trailing = rates[max(0, idx - lookback_hours):idx]
        new = func(trailing)
        turnover = 0.5 * float(np.abs(new - current).sum())
        records.append({"hour_idx": int(idx),
                        "weights": [float(w) for w in new],
                        "turnover_oneway": turnover})
        weights[idx:] = new
        current = new
    return weights, records


def evaluate_scheme(rates, weights, turnover_oneway_total=0.0,
                    round_trip_bp=R.ROUND_TRIP_BP,
                    drag_apr=R.SPOT_DRAG_APR,
                    notional=R.TOTAL_NOTIONAL_USD, coins=R.COINS):
    """Gross/net APR of one weighting over the full window.

    Net = funding - drag - one entry+exit round trip on the
    full notional - round-trip bp on cumulative one-way
    turnover notional. APRs annualise on `notional` over the
    window length.
    """
    rates = np.asarray(rates, dtype=float)
    weights = np.asarray(weights, dtype=float)
    n_hours = len(rates)
    years = n_hours / R.HOURS_PER_YEAR
    per_coin_usd = (weights * rates).sum(axis=0) * notional
    funding_usd = float(per_coin_usd.sum())
    drag_usd = drag_apr * notional * years
    entry_exit_usd = round_trip_bp * 1e-4 * notional
    turnover_usd = (round_trip_bp * 1e-4
                    * turnover_oneway_total * notional)
    denom = notional * years
    return {
        "funding_usd": funding_usd,
        "gross_apr": funding_usd / denom,
        "drag_usd": float(drag_usd),
        "entry_exit_cost_usd": float(entry_exit_usd),
        "turnover_oneway_total": float(turnover_oneway_total),
        "turnover_cost_usd": float(turnover_usd),
        "net_apr_before_turnover": (funding_usd - drag_usd
                                    - entry_exit_usd) / denom,
        "net_apr": (funding_usd - drag_usd - entry_exit_usd
                    - turnover_usd) / denom,
        "per_coin_funding_usd": {c: float(v) for c, v
                                 in zip(coins, per_coin_usd)},
        "avg_weights": {c: float(w) for c, w
                        in zip(coins, weights.mean(axis=0))},
        "final_weights": {c: float(w) for c, w
                          in zip(coins, weights[-1])},
    }


def evaluate_gate(schemes):
    """Pre-registered gate (CALIBRATION.md).

    PASS iff best non-equal net APR beats equal-weight net APR
    by > 0.5pp after turnover costs.
    """
    equal_net = schemes["equal"]["net_apr"]
    contenders = {k: v["net_apr"] for k, v in schemes.items()
                  if k != "equal"}
    best_scheme = max(contenders, key=contenders.get)
    edge = contenders[best_scheme] - equal_net
    return {"equal_net_apr": equal_net,
            "best_non_equal_scheme": best_scheme,
            "best_non_equal_net_apr": contenders[best_scheme],
            "edge_apr": edge,
            "min_edge_apr_exclusive": R.GATE_MIN_EDGE_APR,
            "passes": bool(edge > R.GATE_MIN_EDGE_APR)}


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    schemes = {}
    for scheme in R.SCHEMES:
        weights, records = weight_schedule(rates, scheme)
        turnover = sum(r["turnover_oneway"] for r in records)
        res = evaluate_scheme(rates, weights, turnover)
        taker = evaluate_scheme(rates, weights, turnover,
                                round_trip_bp=R.TAKER_ROUND_TRIP_BP)
        schemes[scheme] = {
            **res,
            "n_rebalances": len(records),
            "rebalances": records,
            "taker_11bp_net_apr": taker["net_apr"],
        }
    gate = evaluate_gate(schemes)
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms": R.WINDOW_END_MS},
        "hours": int(len(t)),
        "coins": list(R.COINS),
        "total_notional_usd": R.TOTAL_NOTIONAL_USD,
        "spot_drag_apr": R.SPOT_DRAG_APR,
        "round_trip_bp": R.ROUND_TRIP_BP,
        "lookback_hours": R.LOOKBACK_HOURS,
        "rebalance_hours": R.REBALANCE_HOURS,
        "schemes": schemes,
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
    }


def summary_lines(res):
    lines = []
    for scheme in R.SCHEMES:
        s = res["schemes"][scheme]
        avg_w = " ".join(f"{c}={s['avg_weights'][c]:.2f}"
                         for c in R.COINS)
        lines.append(
            f"{scheme}: gross APR={100 * s['gross_apr']:.2f}% "
            f"net-before-turnover="
            f"{100 * s['net_apr_before_turnover']:.2f}% "
            f"net APR={100 * s['net_apr']:.2f}% "
            f"(taker 11bp {100 * s['taker_11bp_net_apr']:.2f}%) "
            f"funding=${s['funding_usd']:,.0f} "
            f"turnover={s['turnover_oneway_total']:.2f}x basket "
            f"over {s['n_rebalances']} rebalances "
            f"(cost ${s['turnover_cost_usd']:,.0f}) avg weights {avg_w}")
    g = res["gate"]
    lines.append(
        f"best non-equal {g['best_non_equal_scheme']} edge over "
        f"equal = {100 * g['edge_apr']:+.2f}pp "
        f"(gate > {100 * g['min_edge_apr_exclusive']:.2f}pp)")
    return lines
