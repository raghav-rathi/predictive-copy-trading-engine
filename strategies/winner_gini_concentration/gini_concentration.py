"""Gini concentration of pooled winner PnL (batch 74).

Batch 68: top-10 trades = 63% of net; batch 73: trimming tails
removes most of expectancy. Here: how unequal is the distribution
of the money itself — Gini coefficient of gross wins (positive
per-trade net PnLs), Gini of loss magnitudes, effective number of
wins (sum w)^2 / sum(w^2) (the equal-sized-win count with the same
concentration), and the top-decile-of-wins share of gross wins —
pooled and per underlying. Gini 0 = perfectly equal, ->1 = one
trade takes all. Diagnostic only; gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_gini_concentration import risk as R

__all__ = ["analyze", "summary_lines", "concentration_stats",
           "gini", "effective_count", "top_decile_share"]


def gini(values: np.ndarray):
    """Gini coefficient of a non-negative sample.

    Sorted-formula: (2 * sum((i+1) * x_i)) / (n * sum x) - (n+1)/n.
    None for an empty sample; 0.0 for a single value or all-zero."""
    x = np.sort(np.asarray(values, dtype=float))
    n = len(x)
    if not n:
        return None
    total = float(x.sum())
    if n == 1 or total <= 0:
        return 0.0
    idx = np.arange(1, n + 1)
    return float((2.0 * float((idx * x).sum())) / (n * total)
                 - (n + 1.0) / n)


def effective_count(values: np.ndarray) -> float:
    """(sum w)^2 / sum(w^2): 1 if one value takes all, n if equal."""
    x = np.asarray(values, dtype=float)
    denom = float((x * x).sum())
    if not len(x) or denom <= 0:
        return 0.0
    return float(x.sum()) ** 2 / denom


def top_decile_share(values: np.ndarray) -> tuple:
    """(share of total held by the largest ceil(10%) values, count)."""
    x = np.sort(np.asarray(values, dtype=float))[::-1]
    n = len(x)
    if not n or float(x.sum()) <= 0:
        return None, 0
    k = max(1, math.ceil(0.10 * n))
    return float(x[:k].sum() / x.sum()), int(k)


def concentration_stats(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    wins = x[x > 0]
    losses = -x[x < 0]  # magnitudes
    share, k = top_decile_share(wins)
    gross_wins = float(wins.sum()) if len(wins) else 0.0
    gross_losses = float(losses.sum()) if len(losses) else 0.0
    pf = (gross_wins / gross_losses if gross_losses > 0
          else (None if gross_wins > 0 else 0.0))
    return {"trades": n, "net_pnl_usd": float(x.sum()) if n else 0.0,
            "win_trades": int(len(wins)), "loss_trades": int(len(losses)),
            "gross_wins_usd": gross_wins,
            "gross_losses_usd": gross_losses,
            "win_gini": gini(wins), "loss_gini": gini(losses),
            "effective_wins": effective_count(wins),
            "effective_losses": effective_count(losses),
            "top_decile_wins_share": share,
            "top_decile_wins_count": k,
            "profit_factor": pf,
            "win_rate": float((x > 0).mean()) if n else 0.0}


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    out = {"trades": n, "total_net_pnl_usd": float(x.sum()) if n else 0.0,
           "pooled": concentration_stats(x), "by_underlying": {}}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = concentration_stats(
                g["net_pnl"].to_numpy(float))
    p = out["pooled"]
    passes = bool(n >= R.GATE_MIN_TRADES
                  and p["win_gini"] is not None
                  and p["win_gini"] <= R.GATE_MAX_WIN_GINI
                  and p["effective_wins"] >= R.GATE_MIN_EFFECTIVE_WINS)
    out["gate"] = {"win_gini": p["win_gini"],
                   "effective_wins": p["effective_wins"],
                   "gate_max_win_gini": R.GATE_MAX_WIN_GINI,
                   "gate_min_effective_wins": R.GATE_MIN_EFFECTIVE_WINS,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, b):
        if not b["trades"]:
            return f"GINI {name} n=0"
        wg = f"{b['win_gini']:.3f}" if b["win_gini"] is not None else "n/a"
        lg = f"{b['loss_gini']:.3f}" if b["loss_gini"] is not None else "n/a"
        share = (f"{100 * b['top_decile_wins_share']:.1f}%"
                 if b["top_decile_wins_share"] is not None else "n/a")
        return (f"GINI {name} n={b['trades']} wins={b['win_trades']} "
                f"losses={b['loss_trades']} "
                f"gross_wins=${b['gross_wins_usd']:.2f} "
                f"gross_losses=${b['gross_losses_usd']:.2f} "
                f"win_gini={wg} loss_gini={lg} "
                f"effective_wins={b['effective_wins']:.1f} "
                f"effective_losses={b['effective_losses']:.1f} "
                f"top_decile_wins_share={share}"
                f"(k={b['top_decile_wins_count']})")

    lines = [fmt("pooled", a["pooled"])]
    for slug, b in sorted(a["by_underlying"].items()):
        lines.append(fmt(slug, b))
    return lines
