"""Weekend vs weekday PnL share of the pooled winner book (batch 71).

Buckets closed trades by UTC weekday of exit_t. Mechanical
confound (CALIBRATION.md): day_of_week_effect enters Mon/Thu and
timed-exits Tue/Fri UTC, so pooled weekend trades are hammer
trades by construction; hammer-only weekend stats are the
economic read. Diagnostic only. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_weekend_pnl_share import risk as R

__all__ = ["analyze", "summary_lines"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _bucket(g: pd.DataFrame, total_trades: int, total_net: float) -> dict:
    n = int(len(g))
    net = float(g["net_pnl"].sum()) if n else 0.0
    wins = float(g.loc[g["net_pnl"] > 0, "net_pnl"].sum()) if n else 0.0
    losses = float(-g.loc[g["net_pnl"] < 0, "net_pnl"].sum()) if n else 0.0
    return {
        "trades": n,
        "trade_share": n / total_trades if total_trades else 0.0,
        "net_pnl_usd": net,
        "net_share": net / total_net if total_net else 0.0,
        "gross_pnl_usd": float(g["gross_pnl"].sum()) if n else 0.0,
        "fees_usd": float(g["fees_usd"].sum()) if n else 0.0,
        "expectancy_usd": net / n if n else 0.0,
        "win_rate": float((g["net_pnl"] > 0).mean()) if n else 0.0,
        "profit_factor": wins / losses if losses else float("inf") if wins else 0.0,
    }


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    total_net = float(trades["net_pnl"].sum()) if n else 0.0
    if n:
        wd = pd.to_datetime(trades["exit_t"], unit="ms", utc=True).dt.weekday
        trades = trades.assign(_wd=wd.to_numpy())
    else:
        trades = trades.assign(_wd=pd.Series(dtype=int))
    weekend = trades[trades["_wd"] >= 5]
    weekday = trades[trades["_wd"] < 5]
    out = {
        "trades": n, "total_net_pnl_usd": total_net,
        "weekend": _bucket(weekend, n, total_net),
        "weekday": _bucket(weekday, n, total_net),
        "by_weekday": {DAYS[d]: _bucket(trades[trades["_wd"] == d], n, total_net)
                       for d in range(7)},
    }
    for col, key in (("underlying", "by_underlying"), ("coin", "by_coin")):
        out[key] = {}
        if n and col in trades.columns:
            for name, g in trades.groupby(col):
                gn, gnet = len(g), float(g["net_pnl"].sum())
                out[key][str(name)] = {
                    "weekend": _bucket(g[g["_wd"] >= 5], gn, gnet),
                    "weekday": _bucket(g[g["_wd"] < 5], gn, gnet),
                }
    wk = out["weekend"]
    gate = {
        "weekend_trades": wk["trades"],
        "weekend_expectancy_usd": wk["expectancy_usd"],
        "min_weekend_expectancy_usd": R.GATE_MIN_WEEKEND_EXPECTANCY_USD,
        "weekend_trade_share": wk["trade_share"],
        "weekend_trade_share_band": [R.GATE_WEEKEND_TRADE_SHARE_MIN,
                                     R.GATE_WEEKEND_TRADE_SHARE_MAX],
        "passes": bool(wk["trades"] > 0
                       and wk["expectancy_usd"] >= R.GATE_MIN_WEEKEND_EXPECTANCY_USD
                       and R.GATE_WEEKEND_TRADE_SHARE_MIN <= wk["trade_share"]
                       <= R.GATE_WEEKEND_TRADE_SHARE_MAX),
    }
    if n == 0:
        gate["reason"] = "no trades"
    out["gate"] = gate
    return out


def summary_lines(a: dict) -> list:
    wk, wd = a["weekend"], a["weekday"]
    lines = [
        f"WKND weekend trades={wk['trades']} ({100*wk['trade_share']:.1f}%) "
        f"net=${wk['net_pnl_usd']:.2f} ({100*wk['net_share']:.1f}% of net) "
        f"exp=${wk['expectancy_usd']:.2f} win={100*wk['win_rate']:.1f}% "
        f"PF={wk['profit_factor']:.2f} | weekday trades={wd['trades']} "
        f"net=${wd['net_pnl_usd']:.2f} exp=${wd['expectancy_usd']:.2f} "
        f"PF={wd['profit_factor']:.2f}",
        "WKND by_day " + " ".join(
            f"{d}:{a['by_weekday'][d]['trades']}t/${a['by_weekday'][d]['net_pnl_usd']:.0f}"
            for d in DAYS),
    ]
    for name, s in a.get("by_underlying", {}).items():
        w = s["weekend"]
        lines.append(
            f"WKND {name} weekend trades={w['trades']} "
            f"({100*w['trade_share']:.1f}% of its trades) "
            f"net=${w['net_pnl_usd']:.2f} exp=${w['expectancy_usd']:.2f}")
    return lines
