"""ATR hard-stop multiplier sweep, pooled winners (batch 66).

Only stop_atr_mult moves (scale {0.75,1,1.25,1.5,2} of the 2.0
baseline, both underlyings); sizing follows the stop distance
(risk_frac / stop), as the live book would. In-sample sweep:
best cell is winner's-curse biased — gate demands a material
margin and even a PASS only earns a forward-paper trial.
Gate pre-registered in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

from strategies.winner_atr_stop_sweep import risk as R

__all__ = ["analyze", "summary_lines"]


def analyze(cells: dict) -> dict:
    """cells: {scale: {"per_slug": {...}, "combined": {...}}}.

    Metrics dicts are combine_results rows (trades, net_pnl_usd,
    profit_factor, expectancy_usd, max_dd_pct, ...)."""
    if 1.0 not in cells:
        return {"gate": {"passes": False, "reason": "no baseline cell"}}
    base = cells[1.0]["combined"]
    net_needed = base["net_pnl_usd"] * (
        1.0 + R.GATE_MIN_NET_IMPROVEMENT_FRAC)
    pf_needed = base["profit_factor"] + R.GATE_MIN_PF_IMPROVEMENT
    challengers = {s: c["combined"] for s, c in cells.items()
                   if s != 1.0}
    best_scale = max(challengers, key=lambda s: challengers[s]["net_pnl_usd"],
                     default=None)
    best = challengers.get(best_scale, {})
    gate = {
        "baseline_net_usd": base["net_pnl_usd"],
        "baseline_pf": base["profit_factor"],
        "min_net_usd": float(net_needed),
        "min_pf": float(pf_needed),
        "best_nonbaseline_scale": best_scale,
        "best_nonbaseline_stop_atr_mult": (
            R.BASELINE_STOP_ATR_MULT * best_scale
            if best_scale is not None else None),
        "best_nonbaseline_net_usd": best.get("net_pnl_usd"),
        "best_nonbaseline_pf": best.get("profit_factor"),
        "passes": bool(best and best["net_pnl_usd"] >= net_needed
                       and best["profit_factor"] >= pf_needed),
        "selection_caveat": "in-sample sweep; best cell is "
                            "winner's-curse biased",
    }
    return {"baseline_scale": 1.0, "gate": gate}


def _row(label: str, m: dict) -> str:
    return (f"{label}: trades={m['trades']} "
            f"win%={100 * m['win_rate']:.1f} "
            f"net=${m['net_pnl_usd']:.2f} "
            f"PF={m['profit_factor']:.2f} "
            f"exp=${m['expectancy_usd']:.2f} "
            f"maxDD={m['max_dd_pct']:.1f}%")


def summary_lines(cells: dict) -> list:
    lines = []
    for scale in sorted(cells):
        mult = R.BASELINE_STOP_ATR_MULT * scale
        for slug, m in cells[scale]["per_slug"].items():
            lines.append(_row(f"scale={scale}x stop={mult:.2f}ATR "
                              f"{slug}", m))
        lines.append(_row(f"scale={scale}x stop={mult:.2f}ATR POOLED",
                          cells[scale]["combined"]))
    return lines
