"""Median / interquartile expectancy of pooled winner book (batch 74).

Batch 73: expectancy survives 5% winsorization ($18.14 vs raw
$27.02) but trimming cuts it to $7.16. Here: where does the centre
of the per-trade net PnL distribution sit — mean, median, quartiles,
interquartile mean (mean of trades within [q25, q75]), 10% trimmed
mean, share of trades net > 0, share above the mean, mean-median
gap — pooled and per underlying. A book whose typical (median /
middle-half) trade loses heavily while the mean is positive is a
tail lottery, not a repeatable edge. Diagnostic only; gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_median_expectancy import risk as R

__all__ = ["analyze", "summary_lines", "distribution_stats",
           "interquartile_mean", "trimmed_mean"]


def interquartile_mean(x: np.ndarray) -> tuple:
    """(mean of trades within [q25, q75] inclusive, count kept).

    Quartiles by linear interpolation (numpy default)."""
    x = np.asarray(x, dtype=float)
    if not len(x):
        return None, 0
    q25, q75 = np.percentile(x, [25.0, 75.0])
    kept = x[(x >= q25) & (x <= q75)]
    return float(kept.mean()), int(len(kept))


def trimmed_mean(x: np.ndarray, frac: float = R.TRIM_FRAC) -> tuple:
    """(mean after dropping the lowest/highest `frac` of trades,
    count kept). Drops floor(frac * n) from each tail."""
    x = np.sort(np.asarray(x, dtype=float))
    n = len(x)
    if not n:
        return None, 0
    k = int(frac * n)
    kept = x[k:n - k] if n - 2 * k > 0 else x
    return float(kept.mean()), int(len(kept))


def distribution_stats(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    if not n:
        return {"trades": 0, "net_pnl_usd": 0.0, "mean_usd": None,
                "median_usd": None, "q25_usd": None, "q75_usd": None,
                "interquartile_mean_usd": None, "interquartile_trades": 0,
                "trimmed_mean_10pct_usd": None, "trimmed_trades": 0,
                "share_positive": 0.0, "share_above_mean": 0.0,
                "mean_median_gap_usd": None, "profit_factor": 0.0,
                "win_rate": 0.0}
    mean = float(x.mean())
    median = float(np.median(x))
    q25, q75 = (float(v) for v in np.percentile(x, [25.0, 75.0]))
    iqm, iqm_n = interquartile_mean(x)
    tm, tm_n = trimmed_mean(x)
    wins = float(x[x > 0].sum())
    losses = float(-x[x < 0].sum())
    pf = wins / losses if losses > 0 else (None if wins > 0 else 0.0)
    return {"trades": n, "net_pnl_usd": float(x.sum()),
            "mean_usd": mean, "median_usd": median,
            "q25_usd": q25, "q75_usd": q75,
            "interquartile_mean_usd": iqm, "interquartile_trades": iqm_n,
            "trimmed_mean_10pct_usd": tm, "trimmed_trades": tm_n,
            "share_positive": float((x > 0).mean()),
            "share_above_mean": float((x > mean).mean()),
            "mean_median_gap_usd": mean - median,
            "profit_factor": pf, "win_rate": float((x > 0).mean())}


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    out = {"trades": n, "total_net_pnl_usd": float(x.sum()) if n else 0.0,
           "pooled": distribution_stats(x), "by_underlying": {}}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = distribution_stats(
                g["net_pnl"].to_numpy(float))
    p = out["pooled"]
    passes = bool(n >= R.GATE_MIN_TRADES
                  and p["interquartile_mean_usd"] is not None
                  and p["interquartile_mean_usd"] > 0
                  and p["median_usd"] is not None
                  and p["median_usd"] >= R.GATE_MIN_MEDIAN_USD)
    out["gate"] = {"interquartile_mean_usd": p["interquartile_mean_usd"],
                   "median_usd": p["median_usd"],
                   "gate_min_median_usd": R.GATE_MIN_MEDIAN_USD,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, b):
        if not b["trades"]:
            return f"MEDIAN {name} n=0"
        return (f"MEDIAN {name} n={b['trades']} "
                f"mean=${b['mean_usd']:.2f} median=${b['median_usd']:.2f} "
                f"q25=${b['q25_usd']:.2f} q75=${b['q75_usd']:.2f} "
                f"IQM=${b['interquartile_mean_usd']:.2f}"
                f"(n={b['interquartile_trades']}) "
                f"trim10=${b['trimmed_mean_10pct_usd']:.2f}"
                f"(n={b['trimmed_trades']}) "
                f"share>0={100 * b['share_positive']:.1f}% "
                f"share>mean={100 * b['share_above_mean']:.1f}% "
                f"mean-median=${b['mean_median_gap_usd']:.2f}")

    lines = [fmt("pooled", a["pooled"])]
    for slug, b in sorted(a["by_underlying"].items()):
        lines.append(fmt(slug, b))
    return lines
