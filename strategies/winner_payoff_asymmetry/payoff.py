"""Payoff asymmetry of the pooled winner book (batch 69).

Avg win/loss, payoff ratio, breakeven win-rate margin, binary
Kelly fraction. Diagnostic only. Gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_payoff_asymmetry import risk as R

__all__ = ["analyze", "summary_lines", "payoff_stats"]


def payoff_stats(net) -> dict:
    net = np.asarray(net, dtype=float)
    wins, losses = net[net > 0], net[net < 0]
    avg_win = float(wins.mean()) if len(wins) else 0.0
    avg_loss = float(-losses.mean()) if len(losses) else 0.0
    payoff = avg_win / avg_loss if avg_loss else 0.0
    p = float(len(wins) / len(net)) if len(net) else 0.0
    be = 1.0 / (1.0 + payoff) if payoff else 1.0
    return {"trades": int(len(net)), "wins": int(len(wins)),
            "losses": int(len(losses)), "win_rate": p,
            "avg_win_usd": avg_win, "avg_loss_usd": avg_loss,
            "median_win_usd": float(np.median(wins)) if len(wins) else 0.0,
            "median_loss_usd": float(np.median(-losses)) if len(losses) else 0.0,
            "payoff_ratio": payoff, "breakeven_win_rate": be,
            "winrate_margin": p - be,
            "kelly_fraction": (p - (1.0 - p) / payoff) if payoff else 0.0,
            "expectancy_usd": float(net.mean()) if len(net) else 0.0}


def analyze(trades: pd.DataFrame) -> dict:
    net = trades["net_pnl"].to_numpy(float) if len(trades) else np.array([])
    pooled = payoff_stats(net)
    per = {}
    if len(trades) and "underlying" in trades:
        for slug, grp in trades.groupby("underlying"):
            per[str(slug)] = payoff_stats(grp["net_pnl"].to_numpy(float))
    gate = {"payoff_ratio": pooled["payoff_ratio"],
            "min_payoff": R.GATE_MIN_PAYOFF,
            "winrate_margin": pooled["winrate_margin"],
            "min_winrate_margin": R.GATE_MIN_WINRATE_MARGIN,
            "passes": bool(pooled["wins"] and pooled["losses"]
                           and pooled["payoff_ratio"] >= R.GATE_MIN_PAYOFF
                           and pooled["winrate_margin"] >= R.GATE_MIN_WINRATE_MARGIN)}
    if not (pooled["wins"] and pooled["losses"]):
        gate["reason"] = "needs both wins and losses"
    return {"trades": pooled["trades"], "pooled": pooled,
            "per_underlying": per, "gate": gate}


def summary_lines(a: dict) -> list:
    p = a["pooled"]
    lines = [f"PAYOFF pooled: avgWin=${p['avg_win_usd']:.2f} avgLoss=${p['avg_loss_usd']:.2f} "
             f"payoff={p['payoff_ratio']:.2f} win%={100 * p['win_rate']:.1f} "
             f"breakeven%={100 * p['breakeven_win_rate']:.1f} "
             f"margin={100 * p['winrate_margin']:.1f}pp kelly={p['kelly_fraction']:.3f}"]
    for slug, s in sorted(a["per_underlying"].items()):
        lines.append(f"PAYOFF {slug}: payoff={s['payoff_ratio']:.2f} "
                     f"win%={100 * s['win_rate']:.1f} margin={100 * s['winrate_margin']:.1f}pp "
                     f"kelly={s['kelly_fraction']:.3f}")
    return lines
