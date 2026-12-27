"""Calmar ratio of the pooled dow+hammer book (batch 78).

Daily pooled net PnL by exit day (UTC), zero-filled for days
with no closes inside the window; equity curve on $30k starting
capital (3 books x $10k, stated explicitly). Annualized return
= (total net / capital) * (365 / window_days), window_days =
(END_MS - START_MS) / 86400000. Max drawdown is the largest
peak-to-trough decline of the daily equity curve, as % of the
peak equity (and in $). Calmar = ann return / maxDD%.
Sterling-style sensitivity: ann return / (maxDD% + 10%).
Underwater share = fraction of days equity closes below its
running peak. Diagnostic only; gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_calmar_ratio import risk as R

__all__ = ["daily_pnl", "analyze", "summary_lines"]


def daily_pnl(trades: pd.DataFrame,
              start_ms: int = R.START_MS,
              end_ms: int = R.END_MS) -> np.ndarray:
    """Net PnL per UTC day, zero-filled, first day = UTC day of
    start_ms, last day = UTC day of (end_ms - 1)."""
    first_day = start_ms // R.DAY_MS
    last_day = (end_ms - 1) // R.DAY_MS
    n_days = int(last_day - first_day + 1)
    daily = np.zeros(n_days)
    if len(trades):
        days = (trades["exit_t"].to_numpy(np.int64) // R.DAY_MS
                - first_day)
        pnl = trades["net_pnl"].to_numpy(float)
        for d, v in zip(days, pnl):
            if 0 <= d < n_days:
                daily[d] += v
    return daily


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    daily = daily_pnl(trades)
    window_days = (R.END_MS - R.START_MS) / R.DAY_MS
    equity = R.CAPITAL_USD + np.cumsum(daily)
    # Include starting capital as the initial peak candidate.
    curve = np.concatenate([[R.CAPITAL_USD], equity])
    peak = np.maximum.accumulate(curve)
    dd_usd_curve = peak - curve
    dd_pct_curve = dd_usd_curve / peak
    max_dd_usd = float(dd_usd_curve.max())
    max_dd_pct = float(dd_pct_curve.max())
    total_net = float(daily.sum())
    ann_return = (total_net / R.CAPITAL_USD) * (365.0 / window_days)
    calmar = ann_return / max_dd_pct if max_dd_pct > 0 else None
    sterling = ann_return / (max_dd_pct + R.STERLING_PENALTY)
    # Underwater: day closes below running peak (peak incl. start).
    day_peak = peak[1:]
    underwater_days = int((equity < day_peak).sum())
    passes = bool(n >= R.GATE_MIN_TRADES and calmar is not None
                  and calmar >= R.GATE_MIN_CALMAR)
    out = {
        "trades": n,
        "capital_usd": R.CAPITAL_USD,
        "window_days": window_days,
        "daily_buckets": int(len(daily)),
        "days_with_closes": int((daily != 0).sum()),
        "total_net_usd": total_net,
        "final_equity_usd": float(equity[-1]) if len(equity) else R.CAPITAL_USD,
        "annualized_return": ann_return,
        "max_drawdown_usd": max_dd_usd,
        "max_drawdown_pct": max_dd_pct,
        "calmar": calmar,
        "sterling_style": sterling,
        "underwater_days": underwater_days,
        "underwater_share": underwater_days / len(daily) if len(daily) else 0.0,
        "gate": {"calmar": calmar,
                 "min_calmar": R.GATE_MIN_CALMAR,
                 "min_trades": R.GATE_MIN_TRADES,
                 "passes": passes},
    }
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    elif calmar is None:
        out["gate"]["reason"] = "zero max drawdown"
    return out


def summary_lines(a: dict) -> list:
    cal = "None" if a["calmar"] is None else f"{a['calmar']:.3f}"
    return [
        f"CALMAR pooled n={a['trades']} net=${a['total_net_usd']:.2f} "
        f"capital=${a['capital_usd']:.0f} window_days={a['window_days']:.2f} "
        f"daily_buckets={a['daily_buckets']} "
        f"days_with_closes={a['days_with_closes']}",
        f"  ann_return={100 * a['annualized_return']:.2f}% "
        f"maxDD=${a['max_drawdown_usd']:.2f} "
        f"({100 * a['max_drawdown_pct']:.2f}%) Calmar={cal} "
        f"Sterling={a['sterling_style']:.3f} "
        f"underwater={a['underwater_days']}/{a['daily_buckets']}d "
        f"({100 * a['underwater_share']:.1f}%) "
        f"final_equity=${a['final_equity_usd']:.2f}",
    ]
