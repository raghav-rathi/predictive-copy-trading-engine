"""Realized drawdown-path anatomy of the pooled winners (batch 65).

Trades sorted by exit time, cumulative net on the $60k pooled
base. Exit-time ordering understates intra-trade MTM drawdown —
stated, not hidden. Gate pre-registered in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_coin_split.coin_split import trade_metrics
from strategies.winner_drawdown_anatomy import risk as R

__all__ = ["analyze", "summary_lines", "episodes"]


def episodes(exit_t: np.ndarray, equity: np.ndarray) -> list:
    """Drawdown episodes: peak idx, trough idx, recovery idx/None."""
    out, peak_i, trough_i = [], 0, 0
    in_dd = False
    for i in range(1, len(equity)):
        if equity[i] >= equity[peak_i]:
            if in_dd:
                out.append((peak_i, trough_i, i))
                in_dd = False
            peak_i, trough_i = i, i
        else:
            in_dd = True
            if equity[i] < equity[trough_i]:
                trough_i = i
    if in_dd:
        out.append((peak_i, trough_i, None))
    return [{"peak_t": int(exit_t[p]), "trough_t": int(exit_t[t]),
             "recovery_t": int(exit_t[r]) if r is not None else None,
             "depth_usd": float(equity[p] - equity[t]),
             "underwater_days": float(
                 ((exit_t[r] if r is not None else exit_t[-1]) - exit_t[p])
                 / 86_400_000.0)}
            for p, t, r in out]


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades) == 0:
        return {"gate": {"passes": False, "reason": "no trades"}}
    tr = trades.sort_values("exit_t").reset_index(drop=True)
    equity = R.BASE_EQUITY_USD + np.concatenate(
        [[0.0], np.cumsum(tr["net_pnl"].to_numpy(float))])
    exit_t = np.concatenate([[int(tr["exit_t"].iloc[0])],
                             tr["exit_t"].to_numpy(np.int64)])
    peak = np.maximum.accumulate(equity)
    dd = peak - equity
    max_dd = float(dd.max())
    eps = episodes(exit_t, equity)
    longest = max((e["underwater_days"] for e in eps), default=0.0)
    net = float(tr["net_pnl"].sum())
    recovery = net / max_dd if max_dd > 0 else float("inf")
    gate = {
        "max_dd_usd": max_dd,
        "max_dd_pct_of_base": 100.0 * max_dd / R.BASE_EQUITY_USD,
        "max_allowed_dd_pct": R.GATE_MAX_DD_PCT,
        "recovery_factor": float(recovery),
        "min_recovery_factor": R.GATE_MIN_RECOVERY_FACTOR,
        "longest_underwater_days": float(longest),
        "max_underwater_days": R.GATE_MAX_UNDERWATER_DAYS,
        "passes": bool(100.0 * max_dd / R.BASE_EQUITY_USD < R.GATE_MAX_DD_PCT
                       and recovery > R.GATE_MIN_RECOVERY_FACTOR
                       and longest < R.GATE_MAX_UNDERWATER_DAYS),
    }
    return {"pooled": trade_metrics(tr), "base_equity_usd": R.BASE_EQUITY_USD,
            "end_equity_usd": float(equity[-1]), "max_dd_usd": max_dd,
            "max_dd_pct_of_base": gate["max_dd_pct_of_base"],
            "recovery_factor": float(recovery),
            "n_episodes": len(eps),
            "longest_underwater_days": float(longest),
            "deepest_episodes": sorted(eps, key=lambda e: -e["depth_usd"])[:5],
            "gate": gate}


def summary_lines(a: dict) -> list:
    lines = [f"maxDD=${a['max_dd_usd']:.2f} ({a['max_dd_pct_of_base']:.2f}% of "
             f"${a['base_equity_usd']:.0f}) recovery={a['recovery_factor']:.2f} "
             f"episodes={a['n_episodes']} "
             f"longest_underwater={a['longest_underwater_days']:.1f}d"]
    for e in a["deepest_episodes"][:3]:
        lines.append(f"EPISODE depth=${e['depth_usd']:.2f} "
                     f"underwater={e['underwater_days']:.1f}d "
                     f"recovered={e['recovery_t'] is not None}")
    return lines
