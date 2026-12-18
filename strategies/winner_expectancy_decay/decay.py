"""Expectancy decay of the pooled winner book (batch 69).

Exit-time-ordered trade-count thirds + OLS slope of per-trade
net on trade index. Diagnostic only. Gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_expectancy_decay import risk as R

__all__ = ["analyze", "summary_lines", "ols_slope"]


def ols_slope(y):
    """(slope per index step, t-stat) of y on 0..n-1."""
    y = np.asarray(y, dtype=float)
    n = len(y)
    if n < 3:
        return 0.0, 0.0
    x = np.arange(n, dtype=float)
    xm, ym = x.mean(), y.mean()
    sxx = float(((x - xm) ** 2).sum())
    slope = float(((x - xm) * (y - ym)).sum() / sxx) if sxx else 0.0
    resid = y - (ym + slope * (x - xm))
    dof = n - 2
    s2 = float((resid ** 2).sum() / dof) if dof > 0 else 0.0
    se = float(np.sqrt(s2 / sxx)) if sxx and s2 > 0 else 0.0
    return slope, (slope / se if se else 0.0)


def _block(net):
    wins, losses = net[net > 0], net[net < 0]
    return {"trades": int(len(net)), "net_usd": float(net.sum()),
            "expectancy_usd": float(net.mean()) if len(net) else 0.0,
            "win_rate": float(len(wins) / len(net)) if len(net) else 0.0,
            "profit_factor": float(wins.sum() / -losses.sum()) if len(losses) and losses.sum() else 0.0}


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades) and "exit_t" in trades:
        t = trades.sort_values("exit_t").reset_index(drop=True)
    else:
        t = trades
    net = t["net_pnl"].to_numpy(float) if len(t) else np.array([])
    blocks = []
    if len(net):
        edges = np.linspace(0, len(net), R.N_BLOCKS + 1).astype(int)
        for i in range(R.N_BLOCKS):
            blocks.append(_block(net[edges[i]:edges[i + 1]]))
    slope, tstat = ols_slope(net)
    first = blocks[0]["expectancy_usd"] if blocks else 0.0
    last = blocks[-1]["expectancy_usd"] if blocks else 0.0
    ratio = (last / first) if first > 0 else None
    gate = {"first_third_expectancy_usd": first,
            "last_third_expectancy_usd": last,
            "last_over_first": ratio,
            "min_last_over_first": R.GATE_MIN_LAST_OVER_FIRST,
            "passes": bool(blocks and last > 0 and ratio is not None
                           and ratio >= R.GATE_MIN_LAST_OVER_FIRST)}
    if first <= 0:
        gate["reason"] = "first-third expectancy <= 0, ratio undefined"
    return {"trades": int(len(net)), "total_net_pnl_usd": float(net.sum()) if len(net) else 0.0,
            "blocks": blocks,
            "slope_usd_per_100_trades": slope * 100.0,
            "slope_t_stat": tstat, "gate": gate}


def summary_lines(a: dict) -> list:
    lines = [f"DECAY block{i + 1}: trades={b['trades']} net=${b['net_usd']:.2f} "
             f"exp=${b['expectancy_usd']:.2f} win%={100 * b['win_rate']:.1f} PF={b['profit_factor']:.2f}"
             for i, b in enumerate(a["blocks"])]
    r = a["gate"]["last_over_first"]
    lines.append(f"DECAY slope=${a['slope_usd_per_100_trades']:.2f}/100trades "
                 f"t={a['slope_t_stat']:.2f} last/first={r if r is None else round(r, 3)}")
    return lines
