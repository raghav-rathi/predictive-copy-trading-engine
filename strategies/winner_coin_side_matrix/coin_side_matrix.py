"""Coin x side matrix of the pooled winner book (batch 74).

Batch 63 split by coin (3/3 positive), batch 64 by side (both
positive) — but never jointly. Here: 3 coins (BTC/ETH/HYPE) x
2 sides (long/short; the exact `side` values strategies/backtest.py
writes into its trades frame) = 6 cells, each with n, net,
expectancy, win rate, PF, plus coin totals and side totals.
Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_coin_side_matrix import risk as R

__all__ = ["analyze", "summary_lines", "cell_stats"]


def cell_stats(x: np.ndarray) -> dict:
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
            "win_rate": float((x > 0).mean()) if n else 0.0,
            "profit_factor": pf,
            "gross_wins_usd": wins, "gross_losses_usd": losses}


def _norm_side(v) -> str:
    return str(v).strip().lower()


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    pooled_net = float(trades["net_pnl"].sum()) if n else 0.0
    cells, coin_totals, side_totals = {}, {}, {}
    unknown = 0
    if n and "coin" in trades.columns and "side" in trades.columns:
        t = trades.copy()
        t["_side"] = t["side"].map(_norm_side)
        unknown = int((~t["_side"].isin(R.SIDES)).sum())
        for coin in R.COINS:
            cells[coin] = {}
            for side in R.SIDES:
                g = t[(t["coin"] == coin) & (t["_side"] == side)]
                cells[coin][side] = cell_stats(g["net_pnl"].to_numpy(float))
            coin_totals[coin] = cell_stats(
                t[t["coin"] == coin]["net_pnl"].to_numpy(float))
        for side in R.SIDES:
            side_totals[side] = cell_stats(
                t[t["_side"] == side]["net_pnl"].to_numpy(float))
    else:
        for coin in R.COINS:
            cells[coin] = {s: cell_stats(np.array([])) for s in R.SIDES}
            coin_totals[coin] = cell_stats(np.array([]))
        side_totals = {s: cell_stats(np.array([])) for s in R.SIDES}
    flat = [cells[c][s] for c in R.COINS for s in R.SIDES]
    positive = int(sum(c["net_pnl_usd"] > 0 for c in flat))
    worst = min(flat, key=lambda c: c["net_pnl_usd"])
    worst_share = (float(-worst["net_pnl_usd"] / pooled_net)
                   if pooled_net > 0 and worst["net_pnl_usd"] < 0 else 0.0)
    passes = bool(n >= R.GATE_MIN_TRADES
                  and pooled_net > 0
                  and positive >= R.GATE_MIN_POSITIVE_CELLS
                  and worst_share <= R.GATE_MAX_CELL_LOSS_SHARE)
    out = {"trades": n, "total_net_pnl_usd": pooled_net,
           "unknown_side_trades": unknown,
           "cells": cells, "coin_totals": coin_totals,
           "side_totals": side_totals,
           "pooled": cell_stats(
               trades["net_pnl"].to_numpy(float) if n else np.array([])),
           "gate": {"positive_cells": positive, "total_cells": 6,
                    "gate_min_positive_cells": R.GATE_MIN_POSITIVE_CELLS,
                    "worst_cell_net_pnl_usd": worst["net_pnl_usd"],
                    "worst_cell_loss_share_of_pooled_net": worst_share,
                    "gate_max_cell_loss_share": R.GATE_MAX_CELL_LOSS_SHARE,
                    "min_trades": R.GATE_MIN_TRADES, "passes": passes}}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, c):
        pf = f"{c['profit_factor']:.2f}" if c["profit_factor"] else "inf"
        return (f"{name} n={c['trades']} net=${c['net_pnl_usd']:.2f} "
                f"exp=${c['expectancy_usd']:.2f} "
                f"win%={100 * c['win_rate']:.1f} PF={pf}")
    lines = []
    for coin in R.COINS:
        for side in R.SIDES:
            lines.append("MATRIX " + fmt(f"{coin}/{side}",
                                         a["cells"][coin][side]))
        lines.append("MATRIX " + fmt(f"{coin}/total",
                                     a["coin_totals"][coin]))
    for side in R.SIDES:
        lines.append("MATRIX " + fmt(f"all/{side}", a["side_totals"][side]))
    g = a["gate"]
    lines.append(f"MATRIX gate positive_cells={g['positive_cells']}/6 "
                 f"worst_cell=${g['worst_cell_net_pnl_usd']:.2f} "
                 f"loss_share={100 * g['worst_cell_loss_share_of_pooled_net']:.1f}%")
    return lines
