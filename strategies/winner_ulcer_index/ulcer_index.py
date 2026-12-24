"""Ulcer index / Martin ratio of the pooled winner book (batch 75).

Max drawdown (batch 65: 3.43%) is one point; the Ulcer index
penalises depth AND duration: sqrt(mean(drawdown_pct^2)) over
daily closes of the pooled equity curve ($60k start = 6 books x
$10k, trades booked on exit day). Martin ratio = annualised
return / Ulcer index; pain index = mean drawdown %. A book that
is underwater 77.9% of days (batch 70) should show it here even
if its max DD looks tame. Diagnostic only; gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_ulcer_index import risk as R

__all__ = ["analyze", "summary_lines", "ulcer_stats",
           "daily_equity", "drawdown_pct", "ulcer_index"]


def daily_equity(trades: pd.DataFrame,
                 start_equity: float = R.START_EQUITY_USD):
    """(day_index, equity) daily closes, forward-filled to last exit."""
    if not len(trades):
        return np.array([]), np.array([])
    day = (trades["exit_t"].to_numpy(np.int64) // 86_400_000)
    pnl = trades["net_pnl"].to_numpy(float)
    first, last = int(day.min()), int(day.max())
    daily = np.zeros(last - first + 1)
    np.add.at(daily, day - first, pnl)
    equity = start_equity + np.cumsum(daily)
    return np.arange(first, last + 1), equity


def drawdown_pct(equity: np.ndarray) -> np.ndarray:
    """Percent below running peak, >= 0."""
    eq = np.asarray(equity, dtype=float)
    if not len(eq):
        return np.array([])
    peak = np.maximum.accumulate(eq)
    return 100.0 * (peak - eq) / peak


def ulcer_index(equity: np.ndarray) -> float:
    dd = drawdown_pct(equity)
    return float(np.sqrt(np.mean(dd ** 2))) if len(dd) else 0.0


def ulcer_stats(trades: pd.DataFrame) -> dict:
    days, equity = daily_equity(trades)
    n = int(len(trades))
    if not len(equity):
        return {"trades": n, "days": 0, "ulcer_pct": None,
                "pain_index_pct": None, "max_dd_pct": None,
                "martin_ratio": None, "annualised_return_pct": None,
                "underwater_day_share": None, "final_equity_usd": None}
    dd = drawdown_pct(equity)
    ulcer = float(np.sqrt(np.mean(dd ** 2)))
    years = max(len(equity) / 365.0, 1e-9)
    ann_ret = 100.0 * ((equity[-1] / R.START_EQUITY_USD)
                       ** (1.0 / years) - 1.0)
    return {"trades": n, "days": int(len(equity)),
            "net_pnl_usd": float(trades["net_pnl"].sum()),
            "ulcer_pct": ulcer,
            "pain_index_pct": float(dd.mean()),
            "max_dd_pct": float(dd.max()),
            "annualised_return_pct": float(ann_ret),
            "martin_ratio": (float(ann_ret / ulcer)
                             if ulcer > 0 else None),
            "underwater_day_share": float((dd > 0).mean()),
            "final_equity_usd": float(equity[-1])}


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    out = {"trades": n,
           "total_net_pnl_usd": float(trades["net_pnl"].sum()) if n else 0.0,
           "pooled": ulcer_stats(trades), "by_underlying": {}}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = ulcer_stats(g)
    p = out["pooled"]
    passes = bool(n >= R.GATE_MIN_TRADES
                  and p["ulcer_pct"] is not None
                  and p["ulcer_pct"] <= R.GATE_MAX_ULCER_PCT
                  and (p["martin_ratio"] is None
                       and p["annualised_return_pct"] > 0
                       or p["martin_ratio"] is not None
                       and p["martin_ratio"] >= R.GATE_MIN_MARTIN))
    out["gate"] = {"ulcer_pct": p["ulcer_pct"],
                   "martin_ratio": p["martin_ratio"],
                   "gate_max_ulcer_pct": R.GATE_MAX_ULCER_PCT,
                   "gate_min_martin": R.GATE_MIN_MARTIN,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, b):
        if not b["trades"]:
            return f"ULCER {name} n=0"
        def f(v, suf=""):
            return "None" if v is None else f"{v:.3f}{suf}"
        return (f"ULCER {name} n={b['trades']} days={b['days']} "
                f"ulcer={f(b['ulcer_pct'],'%')} pain={f(b['pain_index_pct'],'%')} "
                f"maxDD={f(b['max_dd_pct'],'%')} "
                f"annRet={f(b['annualised_return_pct'],'%')} "
                f"martin={f(b['martin_ratio'])} "
                f"underwater={100*b['underwater_day_share']:.1f}%")
    lines = [fmt("pooled", a["pooled"])]
    for slug in sorted(a["by_underlying"]):
        lines.append(fmt(slug, a["by_underlying"][slug]))
    return lines
