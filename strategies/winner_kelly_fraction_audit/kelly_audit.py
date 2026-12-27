"""Kelly fraction audit on the pooled dow+hammer book (batch 78).

Binary Kelly f* = p - (1-p)/b, p = win rate, b = avg win /
|avg loss|, from pooled closed-trade net PnL.

Empirical growth: stake fraction f scales a $100 risk unit
(1% of a $10k book); bankroll multiplier per trade is
1 + f * (net_pnl_i / 100), so f=1 replays each trade's dollar
PnL as a percentage of a $100 unit. Growth g(f) =
mean(log(1 + f * net_pnl_i / 100)) over pooled trades, grid
f in [0, 2] step 0.01; f values that make any multiplier
<= 0 have g = -inf (ruin on the worst trade). Growth-optimal
f is the grid argmax. Diagnostic only; gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_kelly_fraction_audit import risk as R

__all__ = ["binary_kelly", "growth_rate", "analyze",
           "summary_lines"]


def binary_kelly(p: float, b: float) -> float:
    """f* = p - (1-p)/b for a binary bet paying b:1."""
    if not 0.0 <= p <= 1.0:
        raise ValueError("p must be in [0, 1]")
    if b <= 0:
        raise ValueError("b must be positive")
    return p - (1.0 - p) / b


def growth_rate(pnls, f: float,
                risk_unit: float = R.RISK_UNIT_USD):
    """mean(log(1 + f*pnl/risk_unit)); None if any multiplier
    <= 0 (ruin), -inf represented as None for JSON safety."""
    x = np.asarray(pnls, dtype=float)
    if len(x) == 0:
        return None
    mult = 1.0 + f * x / risk_unit
    if np.any(mult <= 0):
        return None
    return float(np.mean(np.log(mult)))


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    wins, losses = x[x > 0], x[x < 0]
    p = float((x > 0).mean()) if n else 0.0
    avg_win = float(wins.mean()) if len(wins) else 0.0
    avg_loss = float(losses.mean()) if len(losses) else 0.0
    b = avg_win / abs(avg_loss) if avg_loss < 0 else None
    f_star = binary_kelly(p, b) if b else None

    grid = [round(i * R.GRID_F_STEP, 10)
            for i in range(int(R.GRID_F_MAX / R.GRID_F_STEP) + 1)]
    curve = [(f, growth_rate(x, f)) for f in grid]
    finite = [(f, g) for f, g in curve if g is not None]
    f_opt, g_opt = (max(finite, key=lambda fg: fg[1])
                    if finite else (None, None))
    half_opt = f_opt / 2.0 if f_opt is not None else None
    g_half_opt = growth_rate(x, half_opt) if half_opt is not None else None
    g_half_binary = (growth_rate(x, f_star / 2.0)
                     if f_star is not None and f_star > 0 else None)
    g_binary = (growth_rate(x, f_star)
                if f_star is not None and f_star > 0 else None)
    # Largest f before the worst trade ruins the multiplier.
    worst = float(x.min()) if n else 0.0
    f_ruin = (-R.RISK_UNIT_USD / worst) if worst < 0 else None

    passes = bool(n >= R.GATE_MIN_TRADES and f_star is not None
                  and 0.0 < f_star <= R.GATE_F_STAR_MAX
                  and g_half_opt is not None and g_half_opt > 0)
    out = {
        "trades": n,
        "net_pnl_usd": float(x.sum()) if n else 0.0,
        "expectancy_usd": float(x.mean()) if n else 0.0,
        "win_rate": p,
        "wins": int(len(wins)), "losses": int(len(losses)),
        "avg_win_usd": avg_win, "avg_loss_usd": avg_loss,
        "payoff_b": b,
        "binary_kelly_f_star": f_star,
        "risk_unit_usd": R.RISK_UNIT_USD,
        "grid": {"f_max": R.GRID_F_MAX, "f_step": R.GRID_F_STEP},
        "growth_optimal_f": f_opt,
        "growth_at_optimal": g_opt,
        "half_growth_optimal_f": half_opt,
        "growth_at_half_growth_optimal": g_half_opt,
        "growth_at_binary_f_star": g_binary,
        "growth_at_half_binary_f_star": g_half_binary,
        "worst_trade_usd": worst,
        "f_ruin_threshold": f_ruin,
        "gate": {"f_star": f_star,
                 "f_star_max": R.GATE_F_STAR_MAX,
                 "growth_at_half_growth_optimal": g_half_opt,
                 "min_trades": R.GATE_MIN_TRADES,
                 "passes": passes},
    }
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(v, spec=".4f"):
        return "None" if v is None else format(v, spec)
    return [
        f"KELLY pooled n={a['trades']} net=${a['net_pnl_usd']:.2f} "
        f"exp=${a['expectancy_usd']:.2f} win%={100 * a['win_rate']:.1f} "
        f"avg_win=${a['avg_win_usd']:.2f} avg_loss=${a['avg_loss_usd']:.2f} "
        f"b={fmt(a['payoff_b'])} binary_f*={fmt(a['binary_kelly_f_star'])}",
        f"  growth-optimal f={fmt(a['growth_optimal_f'], '.2f')} "
        f"g={fmt(a['growth_at_optimal'], '.6f')} "
        f"half-opt f={fmt(a['half_growth_optimal_f'], '.3f')} "
        f"g(half-opt)={fmt(a['growth_at_half_growth_optimal'], '.6f')} "
        f"g(f*)={fmt(a['growth_at_binary_f_star'], '.6f')} "
        f"g(f*/2)={fmt(a['growth_at_half_binary_f_star'], '.6f')} "
        f"worst=${a['worst_trade_usd']:.2f} "
        f"f_ruin={fmt(a['f_ruin_threshold'])}",
    ]
