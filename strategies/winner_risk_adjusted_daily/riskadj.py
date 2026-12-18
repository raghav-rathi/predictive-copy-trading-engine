"""Downside risk-adjusted daily stats of the pooled book (batch 69).

Daily realised PnL (UTC exit date, zero-filled) on a $60k base:
Sortino, Calmar, Ulcer index, max DD. Diagnostic only.
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_risk_adjusted_daily import risk as R

__all__ = ["analyze", "summary_lines", "sortino"]


def sortino(daily_net, base=R.BASE_EQUITY_USD):
    r = np.asarray(daily_net, dtype=float) / base
    downside = np.sqrt(np.mean(np.minimum(r, 0.0) ** 2)) if len(r) else 0.0
    if downside == 0:
        return 0.0
    return float(r.mean() / downside * np.sqrt(R.DAYS_PER_YEAR))


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades) and "exit_t" in trades:
        days = pd.to_datetime(trades["exit_t"], unit="ms", utc=True).dt.floor("D")
        daily = trades.groupby(days)["net_pnl"].sum()
        idx = pd.date_range(daily.index.min(), daily.index.max(), freq="D", tz="UTC")
        daily = daily.reindex(idx, fill_value=0.0)
    else:
        daily = pd.Series(dtype=float)
    d = daily.to_numpy(float)
    total = float(d.sum()) if len(d) else 0.0
    equity = R.BASE_EQUITY_USD + np.cumsum(d)
    peak = np.maximum.accumulate(equity) if len(d) else np.array([])
    dd = (peak - equity) / peak if len(d) else np.array([])
    max_dd = float(dd.max()) if len(dd) else 0.0
    ann_ret = (total / R.BASE_EQUITY_USD) * (R.DAYS_PER_YEAR / len(d)) if len(d) else 0.0
    calmar = ann_ret / max_dd if max_dd else 0.0
    ulcer = float(np.sqrt(np.mean((100.0 * dd) ** 2))) if len(dd) else 0.0
    srt = sortino(d)
    gate = {"sortino": srt, "min_sortino": R.GATE_MIN_SORTINO,
            "calmar": float(calmar), "min_calmar": R.GATE_MIN_CALMAR,
            "passes": bool(total > 0 and srt >= R.GATE_MIN_SORTINO
                           and calmar >= R.GATE_MIN_CALMAR)}
    if total <= 0:
        gate["reason"] = "pooled net <= 0"
    return {"trades": int(len(trades)), "days": int(len(d)),
            "active_days": int((d != 0).sum()) if len(d) else 0,
            "total_net_pnl_usd": total,
            "daily_mean_usd": float(d.mean()) if len(d) else 0.0,
            "daily_std_usd": float(d.std(ddof=1)) if len(d) > 1 else 0.0,
            "best_day_usd": float(d.max()) if len(d) else 0.0,
            "worst_day_usd": float(d.min()) if len(d) else 0.0,
            "sortino": srt, "calmar": float(calmar),
            "annualised_return": float(ann_ret),
            "max_dd_pct": 100.0 * max_dd, "ulcer_index": ulcer,
            "gate": gate}


def summary_lines(a: dict) -> list:
    return [f"RISKADJ days={a['days']} active={a['active_days']} "
            f"mean=${a['daily_mean_usd']:.2f} std=${a['daily_std_usd']:.2f} "
            f"best=${a['best_day_usd']:.2f} worst=${a['worst_day_usd']:.2f} "
            f"sortino={a['sortino']:.2f} calmar={a['calmar']:.2f} "
            f"maxDD={a['max_dd_pct']:.2f}% ulcer={a['ulcer_index']:.2f} "
            f"annRet={100 * a['annualised_return']:.1f}%"]
