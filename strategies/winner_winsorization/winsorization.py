"""Winsorization robustness of pooled winner expectancy (batch 73).

Batch 68: top-10 trades = 63% of net. Here: expectancy / PF /
net after winsorizing per-trade net PnL at 1%/99% and 5%/95%
(clip to percentile bounds, linear-interpolation percentiles),
plus trimmed variants (outside-bounds trades dropped), pooled
and per underlying. Diagnostic only; gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_winsorization import risk as R

__all__ = ["analyze", "summary_lines", "book_stats", "winsorize", "trim"]


def book_stats(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    wins = float(x[x > 0].sum()) if n else 0.0
    losses = float(-x[x < 0].sum()) if n else 0.0
    if losses > 0:
        pf = wins / losses
    elif wins > 0:
        pf = None  # no losses: PF unbounded, reported as null
    else:
        pf = 0.0
    return {"trades": n, "net_pnl_usd": float(x.sum()) if n else 0.0,
            "expectancy_usd": float(x.mean()) if n else 0.0,
            "profit_factor": pf,
            "gross_wins_usd": wins, "gross_losses_usd": losses,
            "win_rate": float((x > 0).mean()) if n else 0.0}


def _bounds(x: np.ndarray, lo_pct: float, hi_pct: float) -> tuple:
    lo, hi = np.percentile(x, [lo_pct, hi_pct])  # linear interp
    return float(lo), float(hi)


def winsorize(x: np.ndarray, lo_pct: float, hi_pct: float) -> dict:
    x = np.asarray(x, dtype=float)
    if not len(x):
        return {"lo_bound_usd": None, "hi_bound_usd": None,
                "clipped_low": 0, "clipped_high": 0, **book_stats(x)}
    lo, hi = _bounds(x, lo_pct, hi_pct)
    clipped = np.clip(x, lo, hi)
    return {"lo_bound_usd": lo, "hi_bound_usd": hi,
            "clipped_low": int((x < lo).sum()),
            "clipped_high": int((x > hi).sum()),
            **book_stats(clipped)}


def trim(x: np.ndarray, lo_pct: float, hi_pct: float) -> dict:
    x = np.asarray(x, dtype=float)
    if not len(x):
        return {"lo_bound_usd": None, "hi_bound_usd": None,
                "dropped_low": 0, "dropped_high": 0, **book_stats(x)}
    lo, hi = _bounds(x, lo_pct, hi_pct)
    kept = x[(x >= lo) & (x <= hi)]
    return {"lo_bound_usd": lo, "hi_bound_usd": hi,
            "dropped_low": int((x < lo).sum()),
            "dropped_high": int((x > hi).sum()),
            **book_stats(kept)}


def _series_block(x: np.ndarray) -> dict:
    out = {"raw": book_stats(x)}
    for lo_pct, hi_pct in R.WINSOR_LEVELS:
        tag = f"{int(lo_pct)}_{int(hi_pct)}"
        out[f"winsorized_{tag}"] = winsorize(x, lo_pct, hi_pct)
        out[f"trimmed_{tag}"] = trim(x, lo_pct, hi_pct)
    return out


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    out = {"trades": n, "total_net_pnl_usd": float(x.sum()) if n else 0.0,
           "pooled": _series_block(x), "by_underlying": {}}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = _series_block(
                g["net_pnl"].to_numpy(float))
    w5 = out["pooled"]["winsorized_5_95"]
    pf = w5["profit_factor"]
    passes = bool(n >= R.GATE_MIN_TRADES
                  and w5["expectancy_usd"] > 0
                  and (pf is None or pf >= R.GATE_MIN_WINSORIZED_PF))
    out["gate"] = {"winsorized_5_95_expectancy_usd": w5["expectancy_usd"],
                   "winsorized_5_95_profit_factor": pf,
                   "gate_min_winsorized_pf": R.GATE_MIN_WINSORIZED_PF,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, b):
        parts = [f"WINSOR {name} n={b['raw']['trades']} "
                 f"raw exp=${b['raw']['expectancy_usd']:.2f} "
                 f"PF={b['raw']['profit_factor']:.2f}"]
        for tag in ("1_99", "5_95"):
            w, t = b[f"winsorized_{tag}"], b[f"trimmed_{tag}"]
            wpf = f"{w['profit_factor']:.2f}" if w["profit_factor"] else "inf"
            tpf = f"{t['profit_factor']:.2f}" if t["profit_factor"] else "inf"
            parts.append(
                f"wins{tag} exp=${w['expectancy_usd']:.2f} PF={wpf} "
                f"net=${w['net_pnl_usd']:.2f} "
                f"clip[{w['lo_bound_usd']:.2f},{w['hi_bound_usd']:.2f}]"
                f"({w['clipped_low']}+{w['clipped_high']}) "
                f"trim{tag} exp=${t['expectancy_usd']:.2f} PF={tpf} "
                f"n={t['trades']}")
        return " | ".join(parts)

    lines = [fmt("pooled", a["pooled"])]
    for slug, b in sorted(a["by_underlying"].items()):
        lines.append(fmt(slug, b))
    return lines
