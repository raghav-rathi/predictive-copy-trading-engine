"""Hold-time distribution / duration-vs-PnL correlation (batch 73).

Is pooled winner expectancy a duration artifact? Duration =
(exit_t-entry_t) hours; distribution by underlying/coin/side,
Pearson+Spearman corr(duration, net PnL) pooled + per
underlying, expectancy by duration bucket. Diagnostic only;
gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_trade_duration import risk as R

__all__ = ["analyze", "summary_lines", "duration_hours",
           "dist_stats", "pearson", "spearman", "bucket_stats"]

HOUR_MS = 3_600_000.0
BUCKETS = (("<=4h", None, 4.0), ("4-12h", 4.0, 12.0),
           ("12-24h", 12.0, 24.0), ("24-72h", 24.0, 72.0),
           (">72h", 72.0, None))


def duration_hours(trades: pd.DataFrame) -> np.ndarray:
    if not len(trades):
        return np.array([])
    return ((trades["exit_t"].to_numpy(float)
             - trades["entry_t"].to_numpy(float)) / HOUR_MS)


def dist_stats(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    if not n:
        return {"trades": 0, "mean_h": 0.0, "median_h": 0.0,
                "p10_h": 0.0, "p90_h": 0.0, "max_h": 0.0,
                "min_h": 0.0, "std_h": 0.0}
    return {"trades": n, "mean_h": float(x.mean()),
            "median_h": float(np.median(x)),
            "p10_h": float(np.quantile(x, 0.10)),
            "p90_h": float(np.quantile(x, 0.90)),
            "max_h": float(x.max()), "min_h": float(x.min()),
            "std_h": float(x.std(ddof=1)) if n > 1 else 0.0}


def pearson(x: np.ndarray, y: np.ndarray) -> float:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) < 2 or x.std() == 0 or y.std() == 0:
        return 0.0
    return float(np.corrcoef(x, y)[0, 1])


def _ranks(x: np.ndarray) -> np.ndarray:
    """Average ranks (ties share the mean rank), 1-based."""
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x), dtype=float)
    sx = np.asarray(x, dtype=float)[order]
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and sx[j + 1] == sx[i]:
            j += 1
        ranks[order[i:j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    return ranks


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) < 2:
        return 0.0
    return pearson(_ranks(np.asarray(x, float)),
                   _ranks(np.asarray(y, float)))


def bucket_stats(dur: np.ndarray, pnl: np.ndarray) -> dict:
    out = {}
    for label, lo, hi in BUCKETS:
        m = np.ones(len(dur), dtype=bool)
        if lo is not None:
            m &= dur > lo
        if hi is not None:
            m &= dur <= hi
        p = pnl[m]
        out[label] = {
            "trades": int(m.sum()),
            "net_pnl_usd": float(p.sum()) if len(p) else 0.0,
            "expectancy_usd": float(p.mean()) if len(p) else 0.0,
            "win_rate": float((p > 0).mean()) if len(p) else 0.0,
            "mean_duration_h": float(dur[m].mean()) if m.any() else 0.0,
        }
    return out


def _group(trades: pd.DataFrame, col: str) -> dict:
    out = {}
    if len(trades) and col in trades.columns:
        for key, g in trades.groupby(col, sort=True):
            d, p = duration_hours(g), g["net_pnl"].to_numpy(float)
            s = dist_stats(d)
            s["pearson_duration_net"] = pearson(d, p)
            s["spearman_duration_net"] = spearman(d, p)
            s["net_pnl_usd"] = float(p.sum())
            s["expectancy_usd"] = float(p.mean()) if len(p) else 0.0
            out[str(key)] = s
    return out


def analyze(trades: pd.DataFrame) -> dict:
    dur = duration_hours(trades)
    pnl = trades["net_pnl"].to_numpy(float) if len(trades) else np.array([])
    pr, sr = pearson(dur, pnl), spearman(dur, pnl)
    out = {"trades": int(len(trades)),
           "total_net_pnl_usd": float(pnl.sum()) if len(pnl) else 0.0,
           "pooled": {**dist_stats(dur),
                      "pearson_duration_net": pr,
                      "spearman_duration_net": sr,
                      "expectancy_usd": float(pnl.mean()) if len(pnl) else 0.0},
           "by_underlying": _group(trades, "underlying"),
           "by_coin": _group(trades, "coin"),
           "by_side": _group(trades, "side"),
           "buckets": bucket_stats(dur, pnl)}
    passes = bool(len(trades) >= R.GATE_MIN_TRADES
                  and abs(pr) <= R.GATE_MAX_ABS_PEARSON)
    out["gate"] = {"pooled_pearson_duration_net": pr,
                   "pooled_spearman_duration_net": sr,
                   "gate_max_abs_pearson": R.GATE_MAX_ABS_PEARSON,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if len(trades) < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    p = a["pooled"]
    lines = [f"DUR pooled n={p['trades']} mean={p['mean_h']:.1f}h "
             f"median={p['median_h']:.1f}h p10={p['p10_h']:.1f}h "
             f"p90={p['p90_h']:.1f}h max={p['max_h']:.1f}h "
             f"pearson={p['pearson_duration_net']:+.3f} "
             f"spearman={p['spearman_duration_net']:+.3f}"]
    for dim in ("by_underlying", "by_coin", "by_side"):
        for k, s in sorted(a[dim].items()):
            lines.append(
                f"DUR {dim[3:]} {k} n={s['trades']} "
                f"mean={s['mean_h']:.1f}h median={s['median_h']:.1f}h "
                f"p90={s['p90_h']:.1f}h max={s['max_h']:.1f}h "
                f"pearson={s['pearson_duration_net']:+.3f}")
    for label, b in a["buckets"].items():
        lines.append(f"DUR bucket {label} n={b['trades']} "
                     f"exp=${b['expectancy_usd']:.2f} "
                     f"net=${b['net_pnl_usd']:.2f} "
                     f"win%={100 * b['win_rate']:.1f}")
    return lines
