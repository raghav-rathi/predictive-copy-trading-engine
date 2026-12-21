"""Newey-West HAC significance of pooled winner expectancy (batch 72).

Batch 71: per-trade net PnL is serially correlated (lag1 +0.381
pooled), so iid SEs overstate significance. Here: naive iid
t-stat vs Newey-West (Bartlett kernel) HAC t-stat for mean
per-trade net PnL, pooled and per underlying, at the automatic
bandwidth floor(4*(n/100)^(2/9)) plus fixed L=5/10, and the
same on daily-aggregated PnL. Diagnostic only; gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_newey_west_significance import risk as R

__all__ = ["analyze", "summary_lines", "auto_bandwidth",
           "long_run_variance", "hac_stats", "daily_series"]

DAY_MS = 86_400_000


def _p_two_sided(z: float) -> float:
    return math.erfc(abs(z) / math.sqrt(2.0))


def auto_bandwidth(n: int) -> int:
    """Newey-West (1994) plug-in rule of thumb, floored, >= 0."""
    if n <= 0:
        return 0
    return int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))


def _autocov(x: np.ndarray, lag: int) -> float:
    """Lag-`lag` autocovariance with the 1/n divisor (NW convention)."""
    d = x - x.mean()
    if lag == 0:
        return float(d @ d) / len(x)
    return float(d[lag:] @ d[:-lag]) / len(x)


def long_run_variance(x: np.ndarray, bandwidth: int) -> float:
    """Bartlett-kernel LRV: gamma_0 + 2*sum_{j=1..L} (1-j/(L+1)) gamma_j.

    Guaranteed non-negative in theory for the Bartlett kernel;
    clamped at 0 against float noise. Bandwidth capped at n-1.
    """
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n == 0:
        return 0.0
    L = max(0, min(int(bandwidth), n - 1))
    lrv = _autocov(x, 0)
    for j in range(1, L + 1):
        lrv += 2.0 * (1.0 - j / (L + 1.0)) * _autocov(x, j)
    return max(lrv, 0.0)


def _t_block(mean: float, se: float) -> dict:
    t = mean / se if se > 0 else 0.0
    return {"se_usd": float(se), "t": float(t),
            "p_two_sided": float(_p_two_sided(t))}


def hac_stats(x: np.ndarray) -> dict:
    """iid vs HAC (auto + fixed bandwidths) inference on mean(x)."""
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    mean = float(x.mean()) if n else 0.0
    std = float(x.std(ddof=1)) if n > 1 else 0.0
    gamma0 = _autocov(x, 0) if n else 0.0
    out = {"n": n, "mean_usd": mean, "std_usd": std,
           "iid": _t_block(mean, std / math.sqrt(n) if n else 0.0),
           "hac": {}}
    specs = [("auto", auto_bandwidth(n))]
    specs += [(f"lag{L}", L) for L in R.FIXED_BANDWIDTHS]
    for name, L in specs:
        lrv = long_run_variance(x, L) if n else 0.0
        block = _t_block(mean, math.sqrt(lrv / n) if n else 0.0)
        block.update({
            "bandwidth": int(L),
            "long_run_variance": float(lrv),
            # Variance inflation vs iid and the implied effective n.
            "variance_ratio_vs_iid": float(lrv / gamma0) if gamma0 > 0 else 0.0,
            "effective_n": float(n * gamma0 / lrv) if lrv > 0 else float(n),
        })
        out["hac"][name] = block
    return out


def daily_series(trades: pd.DataFrame) -> np.ndarray:
    """Net PnL summed by UTC exit day, first-to-last exit day
    inclusive, zero-PnL calendar days included."""
    if not len(trades) or "exit_t" not in trades.columns:
        return np.array([])
    days = (trades["exit_t"].to_numpy(dtype=np.int64) // DAY_MS)
    pnl = trades["net_pnl"].to_numpy(float)
    span = int(days.max() - days.min()) + 1
    out = np.zeros(span)
    np.add.at(out, days - days.min(), pnl)
    return out


def _sorted(trades: pd.DataFrame) -> pd.DataFrame:
    if not len(trades):
        return trades
    cols = [c for c in ("exit_t", "entry_t", "underlying", "coin")
            if c in trades.columns]
    return trades.sort_values(cols).reset_index(drop=True) if cols else trades


def analyze(trades: pd.DataFrame) -> dict:
    t = _sorted(trades)
    x = t["net_pnl"].to_numpy(float) if len(t) else np.array([])
    pooled = hac_stats(x)
    pooled["trades"] = pooled.pop("n")
    out = {"trades": int(len(t)),
           "total_net_pnl_usd": float(x.sum()) if len(x) else 0.0,
           "pooled": pooled, "by_underlying": {}}
    if len(t) and "underlying" in t.columns:
        for slug, g in t.groupby("underlying", sort=True):
            s = hac_stats(g["net_pnl"].to_numpy(float))
            s["trades"] = s.pop("n")
            out["by_underlying"][str(slug)] = s
    daily = hac_stats(daily_series(t))
    daily["days"] = daily.pop("n")
    out["daily"] = daily
    hac_t = pooled["hac"]["auto"]["t"]
    passes = bool(len(t) >= R.GATE_MIN_TRADES and hac_t >= R.GATE_MIN_HAC_T)
    out["gate"] = {"pooled_hac_t_auto": hac_t,
                   "pooled_iid_t": pooled["iid"]["t"],
                   "auto_bandwidth": pooled["hac"]["auto"]["bandwidth"],
                   "gate_min_hac_t": R.GATE_MIN_HAC_T,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if len(t) < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, s, unit):
        h = s["hac"]
        return (f"NW {name} {unit}={s.get('trades', s.get('days'))} "
                f"mean=${s['mean_usd']:.2f} iid_t={s['iid']['t']:+.2f} "
                f"hac_t_auto(L={h['auto']['bandwidth']})={h['auto']['t']:+.2f}"
                f"(p={h['auto']['p_two_sided']:.3f},"
                f"n_eff={h['auto']['effective_n']:.0f}) "
                f"hac_t_lag5={h['lag5']['t']:+.2f} "
                f"hac_t_lag10={h['lag10']['t']:+.2f}")
    lines = [fmt("pooled", a["pooled"], "n")]
    for slug, s in sorted(a["by_underlying"].items()):
        lines.append(fmt(slug, s, "n"))
    lines.append(fmt("daily", a["daily"], "days"))
    return lines
