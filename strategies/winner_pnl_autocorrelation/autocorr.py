"""Serial autocorrelation of pooled winner per-trade net PnL (batch 71).

Exit-time order. Pearson rho at lags 1/2/3/5/10, white-noise
SE ~1/sqrt(n), sign-run test vs independence, dow/hammer split.
Diagnostic only. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_pnl_autocorrelation import risk as R

__all__ = ["analyze", "summary_lines", "autocorr", "sign_runs"]


def _p_two_sided(z: float) -> float:
    return math.erfc(abs(z) / math.sqrt(2.0))


def autocorr(x: np.ndarray, lag: int) -> float:
    x = np.asarray(x, dtype=float)
    if len(x) <= lag + 1:
        return 0.0
    a, b = x[:-lag], x[lag:]
    if a.std() == 0 or b.std() == 0:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def sign_runs(x: np.ndarray) -> dict:
    signs = [1 if v > 0 else -1 for v in x if v != 0]
    n1 = sum(1 for s in signs if s > 0)
    n2 = len(signs) - n1
    if n1 == 0 or n2 == 0:
        return {"n_win": n1, "n_loss": n2, "runs": 1 if signs else 0,
                "expected_runs": 1.0 if signs else 0.0, "z": 0.0, "p": 1.0}
    runs = 1 + sum(1 for i in range(1, len(signs)) if signs[i] != signs[i - 1])
    n = n1 + n2
    mu = 2.0 * n1 * n2 / n + 1.0
    var = (2.0 * n1 * n2 * (2.0 * n1 * n2 - n)) / (n * n * (n - 1.0))
    z = (runs - mu) / math.sqrt(var) if var > 0 else 0.0
    return {"n_win": n1, "n_loss": n2, "runs": int(runs),
            "expected_runs": mu, "z": float(z), "p": float(_p_two_sided(z))}


def _series_stats(x: np.ndarray) -> dict:
    n = int(len(x))
    se = 1.0 / math.sqrt(n) if n else 0.0
    lags = {}
    for lag in R.LAGS:
        rho = autocorr(x, lag)
        z = rho / se if se else 0.0
        lags[str(lag)] = {"rho": rho, "se_white_noise": se, "z": float(z),
                          "p_two_sided": float(_p_two_sided(z))}
    return {"trades": n,
            "mean_net_pnl_usd": float(x.mean()) if n else 0.0,
            "std_net_pnl_usd": float(x.std(ddof=1)) if n > 1 else 0.0,
            "lags": lags,
            "max_abs_rho": max((abs(v["rho"]) for v in lags.values()), default=0.0),
            "sign_runs": sign_runs(x)}


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades):
        cols = [c for c in ("exit_t", "entry_t", "underlying", "coin")
                if c in trades.columns]
        t = trades.sort_values(cols).reset_index(drop=True) if cols else trades
    else:
        t = trades
    x = t["net_pnl"].to_numpy(float) if len(t) else np.array([])
    pooled = _series_stats(x)
    out = {"trades": int(len(t)),
           "total_net_pnl_usd": float(x.sum()) if len(x) else 0.0,
           "pooled": pooled, "by_underlying": {}}
    if len(t) and "underlying" in t.columns:
        for slug, g in t.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = _series_stats(
                g["net_pnl"].to_numpy(float))
    passes = bool(len(t) >= R.GATE_MIN_TRADES
                  and pooled["max_abs_rho"] <= R.GATE_MAX_ABS_RHO)
    out["gate"] = {"max_abs_rho": pooled["max_abs_rho"],
                   "gate_max_abs_rho": R.GATE_MAX_ABS_RHO,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if len(t) < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, s):
        lags = " ".join(f"L{k}={v['rho']:+.3f}(p={v['p_two_sided']:.3f})"
                        for k, v in s["lags"].items())
        sr = s["sign_runs"]
        return (f"AUTOCORR {name} n={s['trades']} {lags} "
                f"max|rho|={s['max_abs_rho']:.3f} "
                f"runs={sr['runs']} exp={sr['expected_runs']:.1f} "
                f"z={sr['z']:+.2f} p={sr['p']:.3f}")
    lines = [fmt("pooled", a["pooled"])]
    for slug, s in sorted(a["by_underlying"].items()):
        lines.append(fmt(slug, s))
    return lines
