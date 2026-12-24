"""Equity-curve linearity (R^2 / K-ratio) of the winner book (batch 75).

A steady edge draws a straight cumulative-PnL line; a lucky
cluster draws steps. OLS of cumulative net PnL (trades ordered
by exit) on trade index: R^2, slope ($/trade), and the K-ratio
(slope / (SE_slope * sqrt(n)), Kestner) which rewards consistency
of the slope, not just its size. Batch 71 found dow PnL serially
correlated and batch 67 expectancy halved first-to-final window —
both should bend this line. Diagnostic only; gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_equity_curve_r2 import risk as R

__all__ = ["analyze", "summary_lines", "curve_stats", "ols"]


def ols(y: np.ndarray) -> dict:
    """OLS y ~ a + b*i for i=1..n: slope, intercept, R^2, K-ratio."""
    y = np.asarray(y, dtype=float)
    n = int(len(y))
    if n < 3:
        return {"n": n, "slope": None, "intercept": None,
                "r2": None, "k_ratio": None, "resid_std": None}
    i = np.arange(1, n + 1, dtype=float)
    im, ym = i.mean(), y.mean()
    sxx = float(((i - im) ** 2).sum())
    slope = float(((i - im) * (y - ym)).sum() / sxx)
    intercept = float(ym - slope * im)
    resid = y - (intercept + slope * i)
    ss_res = float((resid ** 2).sum())
    ss_tot = float(((y - ym) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else None
    resid_std = float(np.sqrt(ss_res / (n - 2)))
    se_slope = resid_std / np.sqrt(sxx)
    k_ratio = (float(slope / (se_slope * np.sqrt(n)))
               if se_slope > 0 else None)
    return {"n": n, "slope": slope, "intercept": intercept,
            "r2": r2, "k_ratio": k_ratio, "resid_std": resid_std}


def curve_stats(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    if not n:
        return {"trades": 0, "net_pnl_usd": 0.0, "r2": None,
                "k_ratio": None, "slope_usd_per_trade": None}
    t = trades.sort_values("exit_t")
    cum = np.cumsum(t["net_pnl"].to_numpy(float))
    fit = ols(cum)
    return {"trades": n, "net_pnl_usd": float(cum[-1]),
            "r2": fit["r2"], "k_ratio": fit["k_ratio"],
            "slope_usd_per_trade": fit["slope"],
            "intercept_usd": fit["intercept"],
            "resid_std_usd": fit["resid_std"]}


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    out = {"trades": n,
           "total_net_pnl_usd": float(trades["net_pnl"].sum()) if n else 0.0,
           "pooled": curve_stats(trades), "by_underlying": {}}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = curve_stats(g)
    p = out["pooled"]
    passes = bool(n >= R.GATE_MIN_TRADES and p["r2"] is not None
                  and p["k_ratio"] is not None
                  and p["r2"] >= R.GATE_MIN_R2
                  and p["k_ratio"] >= R.GATE_MIN_K_RATIO)
    out["gate"] = {"r2": p["r2"], "k_ratio": p["k_ratio"],
                   "gate_min_r2": R.GATE_MIN_R2,
                   "gate_min_k_ratio": R.GATE_MIN_K_RATIO,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, b):
        if not b["trades"]:
            return f"CURVE {name} n=0"
        def f(v):
            return "None" if v is None else f"{v:.3f}"
        return (f"CURVE {name} n={b['trades']} net=${b['net_pnl_usd']:.2f} "
                f"R2={f(b['r2'])} K={f(b['k_ratio'])} "
                f"slope=${b['slope_usd_per_trade']:.2f}/trade "
                f"residStd=${b['resid_std_usd']:.2f}")
    lines = [fmt("pooled", a["pooled"])]
    for slug in sorted(a["by_underlying"]):
        lines.append(fmt(slug, a["by_underlying"][slug]))
    return lines
