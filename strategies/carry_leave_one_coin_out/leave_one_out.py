"""Leave-one-coin-out carry robustness (batch 81).

Batches 66/79 showed HYPE carries the basket (BTC/ETH legs sub-gate).
This asks the operational question: if any one leg becomes
unavailable (delisting, borrow recall, venue halt), does the
remaining 2-coin always-on basket still clear the 4.5% gate?
Diagnostic only. Paper only."""
from __future__ import annotations
import itertools
import numpy as np
from strategies.carry_leave_one_coin_out import risk as R
__all__ = ["basket_stats", "analyze", "summary_lines"]

def basket_stats(rates: np.ndarray, cost_bp: float) -> dict:
    """rates: [hours, legs] hourly funding. $10k/leg always-on."""
    hours, legs = rates.shape
    years = hours / (24 * 365)
    capital = R.NOTIONAL_PER_LEG * legs
    gross = float((rates * R.NOTIONAL_PER_LEG).sum())
    drag = R.SPOT_DRAG_ANNUAL * capital * years
    cost = cost_bp / 1e4 * capital
    net = gross - drag - cost
    return {"legs": int(legs), "hours": int(hours), "years": years,
            "capital_usd": capital, "gross_funding_usd": gross,
            "spot_drag_usd": drag, "round_trip_cost_usd": cost,
            "net_usd": net, "net_apr": net / capital / years if years else 0.0}

def analyze(t, rates, coins=R.COINS) -> dict:
    idx = {c: i for i, c in enumerate(coins)}
    out = {"hours": int(len(t)), "baskets": {}, "singles": {}}
    for model, bp in R.COST_BP.items():
        out["baskets"][model] = {}
        for drop in coins:
            keep = [c for c in coins if c != drop]
            stats = basket_stats(rates[:, [idx[c] for c in keep]], bp)
            stats["keep"] = keep
            out["baskets"][model][f"drop_{drop}"] = stats
        full = basket_stats(rates, bp)
        full["keep"] = list(coins)
        out["baskets"][model]["full"] = full
        out["singles"][model] = {c: basket_stats(rates[:, [idx[c]]], bp)
                                 for c in coins}
    haircut = out["baskets"]["maker_haircut"]
    failing = sorted(k for k, v in haircut.items()
                     if k != "full" and v["net_apr"] < R.GATE_MIN_APR)
    out["gate"] = {"min_apr": R.GATE_MIN_APR, "failing_baskets": failing,
                   "passes": bool(not failing)}
    # Counted-print fields: full basket under haircut, for the runner.
    full = haircut["full"]
    out.update({"trades": 1, "net_pnl_usd": full["net_usd"],
                "expectancy_usd": full["net_usd"], "win_rate": 1.0})
    return out

def summary_lines(a: dict) -> list:
    lines = [f"LOCO hours={a['hours']}"]
    for model in R.COST_BP:
        for name, s in a["baskets"][model].items():
            lines.append(f"LOCO {model} {name} keep={'+'.join(s['keep'])} "
                         f"net=${s['net_usd']:.2f} APR={100*s['net_apr']:.2f}%")
        for c, s in a["singles"][model].items():
            lines.append(f"LOCO {model} single {c} net=${s['net_usd']:.2f} "
                         f"APR={100*s['net_apr']:.2f}%")
    return lines
