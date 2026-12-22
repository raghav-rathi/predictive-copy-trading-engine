"""Historical VaR / Expected Shortfall of the winner book (batch 73).

Loss-positive convention: loss = -net_pnl; VaR/ES reported as
positive dollar loss amounts. Per-trade 95/99 pooled + per
underlying; daily-aggregated (UTC exit day, zero days included)
95/99. Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_var_es import risk as R

__all__ = ["analyze", "summary_lines", "var_es", "daily_series"]

DAY_MS = 86_400_000


def var_es(pnl: np.ndarray, alpha: float) -> dict:
    """Historical VaR/ES at `alpha`, loss-positive.

    VaR = empirical alpha-quantile of losses (-pnl), numpy
    linear interpolation. ES = mean of losses >= VaR.
    """
    pnl = np.asarray(pnl, dtype=float)
    if not len(pnl):
        return {"var_usd": 0.0, "es_usd": 0.0, "tail_obs": 0}
    losses = -pnl
    var = float(np.quantile(losses, alpha))
    tail = losses[losses >= var]
    return {"var_usd": var,
            "es_usd": float(tail.mean()) if len(tail) else var,
            "tail_obs": int(len(tail))}


def _block(pnl: np.ndarray, unit: str) -> dict:
    pnl = np.asarray(pnl, dtype=float)
    out = {unit: int(len(pnl)),
           "mean_usd": float(pnl.mean()) if len(pnl) else 0.0,
           "std_usd": float(pnl.std(ddof=1)) if len(pnl) > 1 else 0.0,
           "worst_usd": float(pnl.min()) if len(pnl) else 0.0,
           "best_usd": float(pnl.max()) if len(pnl) else 0.0}
    for alpha in R.ALPHAS:
        out[f"var{int(alpha * 100)}"] = var_es(pnl, alpha)
    return out


def daily_series(trades: pd.DataFrame) -> np.ndarray:
    """Net PnL summed by UTC exit day, first-to-last exit day
    inclusive, zero-PnL calendar days included."""
    if not len(trades) or "exit_t" not in trades.columns:
        return np.array([])
    days = trades["exit_t"].to_numpy(dtype=np.int64) // DAY_MS
    pnl = trades["net_pnl"].to_numpy(float)
    out = np.zeros(int(days.max() - days.min()) + 1)
    np.add.at(out, days - days.min(), pnl)
    return out


def analyze(trades: pd.DataFrame) -> dict:
    pnl = trades["net_pnl"].to_numpy(float) if len(trades) else np.array([])
    pooled = _block(pnl, "trades")
    daily = _block(daily_series(trades), "days")
    out = {"trades": int(len(trades)),
           "total_net_pnl_usd": float(pnl.sum()) if len(pnl) else 0.0,
           "convention": "loss-positive: loss=-net_pnl, VaR/ES in "
                         "positive dollar loss amounts",
           "pooled_per_trade": pooled, "daily": daily,
           "by_underlying": {}, "daily_by_underlying": {}}
    if len(trades) and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = _block(
                g["net_pnl"].to_numpy(float), "trades")
            out["daily_by_underlying"][str(slug)] = _block(
                daily_series(g), "days")
    es95 = pooled["var95"]["es_usd"]
    dvar99 = daily["var99"]["var_usd"]
    passes = bool(len(trades) >= R.GATE_MIN_TRADES
                  and es95 <= R.GATE_MAX_PER_TRADE_ES95_USD
                  and dvar99 <= R.GATE_MAX_DAILY_VAR99_USD)
    out["gate"] = {"per_trade_es95_usd": es95,
                   "daily_var99_usd": dvar99,
                   "gate_max_per_trade_es95_usd":
                       R.GATE_MAX_PER_TRADE_ES95_USD,
                   "gate_max_daily_var99_usd":
                       R.GATE_MAX_DAILY_VAR99_USD,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if len(trades) < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, s, unit):
        return (f"VaR {name} {unit}={s.get('trades', s.get('days'))} "
                f"mean=${s['mean_usd']:.2f} worst=${s['worst_usd']:.2f} "
                f"VaR95=${s['var95']['var_usd']:.2f} "
                f"ES95=${s['var95']['es_usd']:.2f} "
                f"VaR99=${s['var99']['var_usd']:.2f} "
                f"ES99=${s['var99']['es_usd']:.2f}")
    lines = [fmt("pooled/trade", a["pooled_per_trade"], "n")]
    for slug, s in sorted(a["by_underlying"].items()):
        lines.append(fmt(f"{slug}/trade", s, "n"))
    lines.append(fmt("pooled/day", a["daily"], "days"))
    for slug, s in sorted(a["daily_by_underlying"].items()):
        lines.append(fmt(f"{slug}/day", s, "days"))
    return lines
