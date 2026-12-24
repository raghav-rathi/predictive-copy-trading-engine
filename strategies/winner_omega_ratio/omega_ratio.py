"""Omega ratio of pooled winner per-trade PnL (batch 75).

Omega(t) = E[max(x-t,0)] / E[max(t-x,0)] — probability-weighted
gains above a hurdle t over probability-weighted losses below it.
Omega(0) is exactly the profit factor, so the informative values
are at positive hurdles: Omega($5) and Omega($20) ask whether the
book still clears a per-trade bar of ~5bp / ~20bp on $10k notional,
which is the fee-hurdle question in distribution form (batch 74:
median trade loses; batch 62: selection uncorrected). Also reports
gain-to-pain (net / sum of loss magnitudes). Diagnostic only;
gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_omega_ratio import risk as R

__all__ = ["analyze", "summary_lines", "omega_stats", "omega",
           "partial_moments", "gain_to_pain"]


def partial_moments(x: np.ndarray, threshold: float) -> tuple:
    """(upside, downside) mean partial moments around threshold."""
    x = np.asarray(x, dtype=float)
    if not len(x):
        return 0.0, 0.0
    return (float(np.maximum(x - threshold, 0.0).mean()),
            float(np.maximum(threshold - x, 0.0).mean()))


def omega(x: np.ndarray, threshold: float = 0.0):
    """Omega ratio at threshold; None if no downside mass."""
    up, down = partial_moments(x, threshold)
    if down <= 0:
        return None
    return up / down


def gain_to_pain(x: np.ndarray):
    """Net PnL per dollar of gross losses; None if no losses."""
    x = np.asarray(x, dtype=float)
    losses = -x[x < 0]
    if not len(x) or float(losses.sum()) <= 0:
        return None
    return float(x.sum() / losses.sum())


def omega_stats(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    out = {"trades": n,
           "net_pnl_usd": float(x.sum()) if n else 0.0,
           "expectancy_usd": float(x.mean()) if n else 0.0,
           "win_rate": float((x > 0).mean()) if n else 0.0,
           "gain_to_pain": gain_to_pain(x),
           "omega": {}, "upside_pm": {}, "downside_pm": {}}
    for t in R.THRESHOLDS_USD:
        up, down = partial_moments(x, t)
        key = f"{t:g}"
        out["omega"][key] = (up / down) if down > 0 else None
        out["upside_pm"][key] = up
        out["downside_pm"][key] = down
    return out


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    out = {"trades": n, "total_net_pnl_usd": float(x.sum()) if n else 0.0,
           "pooled": omega_stats(x), "by_underlying": {}}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = omega_stats(
                g["net_pnl"].to_numpy(float))
    p = out["pooled"]["omega"]
    o5, o20 = p.get("5"), p.get("20")
    passes = bool(n >= R.GATE_MIN_TRADES and o5 is not None
                  and o20 is not None
                  and o5 >= R.GATE_MIN_OMEGA_5
                  and o20 >= R.GATE_MIN_OMEGA_20)
    out["gate"] = {"omega_5": o5, "omega_20": o20,
                   "gate_min_omega_5": R.GATE_MIN_OMEGA_5,
                   "gate_min_omega_20": R.GATE_MIN_OMEGA_20,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, b):
        if not b["trades"]:
            return f"OMEGA {name} n=0"
        o = b["omega"]
        def f(v):
            return "None" if v is None else f"{v:.3f}"
        return (f"OMEGA {name} n={b['trades']} net=${b['net_pnl_usd']:.2f} "
                f"exp=${b['expectancy_usd']:.2f} "
                f"Omega0={f(o['0'])} Omega5={f(o['5'])} "
                f"Omega10={f(o['10'])} Omega20={f(o['20'])} "
                f"gainToPain={f(b['gain_to_pain'])}")
    lines = [fmt("pooled", a["pooled"])]
    for slug in sorted(a["by_underlying"]):
        lines.append(fmt(slug, a["by_underlying"][slug]))
    return lines
