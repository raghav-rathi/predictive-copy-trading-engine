"""Schwager gain-to-pain ratio on the pooled dow+hammer book (batch 79).

Gain-to-pain = sum(all period net PnL) / |sum(losing period net
PnL)|, periods by trade exit time (UTC). Monthly is primary,
daily secondary. Periods are calendar months/days containing at
least one close; zero-PnL periods cannot change the ratio (they
add 0 to both sums), so excluding them is exact, and their count
is reported via the span fields. If there are no losing periods
the ratio is unbounded: reported as None with unbounded=True
(JSON-safe), and the gate treats a positive-net unbounded ratio
as >= threshold. Diagnostic only; gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_gain_to_pain_ratio import risk as R

__all__ = ["gain_to_pain", "period_table", "analyze",
           "summary_lines"]


def gain_to_pain(period_pnls):
    """sum(all) / |sum(losing)|; None if no losing period
    (unbounded when net > 0) or no periods at all."""
    x = np.asarray(period_pnls, dtype=float)
    if len(x) == 0:
        return None
    pain = abs(float(x[x < 0].sum()))
    if pain == 0.0:
        return None
    return float(x.sum()) / pain


def _period_stats(labels, values, label_key):
    """Stats + table for one period granularity."""
    vals = [float(v) for v in values]
    losing = [v for v in vals if v < 0]
    ratio = gain_to_pain(vals)
    worst_i = int(np.argmin(vals)) if vals else None
    best_i = int(np.argmax(vals)) if vals else None
    return {
        "n_periods": len(vals),
        "n_losing_periods": len(losing),
        "n_winning_periods": int(sum(1 for v in vals if v > 0)),
        "total_net_usd": float(sum(vals)),
        "losing_periods_sum_usd": float(sum(losing)),
        "gain_to_pain": ratio,
        "unbounded": bool(vals and not losing
                          and sum(vals) > 0),
        "worst_period": ({label_key: labels[worst_i],
                          "net_pnl_usd": vals[worst_i]}
                         if worst_i is not None else None),
        "best_period": ({label_key: labels[best_i],
                         "net_pnl_usd": vals[best_i]}
                        if best_i is not None else None),
        "table": [{label_key: lab, "net_pnl_usd": v}
                  for lab, v in zip(labels, vals)],
    }


def period_table(trades: pd.DataFrame, freq: str):
    """(labels, net PnL sums) grouped by exit month ('M') or
    exit day ('D'), UTC, chronological, closes only."""
    if len(trades) == 0:
        return [], []
    ts = pd.to_datetime(trades["exit_t"].to_numpy(np.int64),
                        unit="ms", utc=True)
    if freq == "M":
        keys = ts.strftime("%Y-%m")
    elif freq == "D":
        keys = ts.strftime("%Y-%m-%d")
    else:
        raise ValueError(f"freq must be 'M' or 'D', got {freq!r}")
    s = pd.Series(trades["net_pnl"].to_numpy(float)).groupby(
        np.asarray(keys)).sum().sort_index()
    return list(s.index), [float(v) for v in s.to_numpy()]


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    m_labels, m_vals = period_table(trades, "M")
    d_labels, d_vals = period_table(trades, "D")
    monthly = _period_stats(m_labels, m_vals, "month")
    daily = _period_stats(d_labels, d_vals, "day")
    # Calendar span (incl. zero-close periods) for context.
    if n:
        ts = pd.to_datetime(trades["exit_t"].to_numpy(np.int64),
                            unit="ms", utc=True)
        monthly["span_months"] = int(
            (ts.max().year - ts.min().year) * 12
            + ts.max().month - ts.min().month + 1)
        daily["span_days"] = int(
            (ts.max().normalize() - ts.min().normalize()).days + 1)
        daily["days_with_closes"] = daily["n_periods"]
    ratio = monthly["gain_to_pain"]
    ratio_ok = bool(monthly["unbounded"]
                    or (ratio is not None
                        and ratio >= R.GATE_MIN_MONTHLY_GAIN_TO_PAIN))
    passes = bool(n >= R.GATE_MIN_TRADES and ratio_ok)
    out = {
        "trades": n,
        "net_pnl_usd": float(x.sum()) if n else 0.0,
        "expectancy_usd": float(x.mean()) if n else 0.0,
        "win_rate": float((x > 0).mean()) if n else 0.0,
        "monthly": monthly,
        "daily": daily,
        "gate": {"monthly_gain_to_pain": ratio,
                 "unbounded": monthly["unbounded"],
                 "min_monthly_gain_to_pain":
                     R.GATE_MIN_MONTHLY_GAIN_TO_PAIN,
                 "min_trades": R.GATE_MIN_TRADES,
                 "passes": passes},
    }
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(v, spec=".4f"):
        return "unbounded" if v is None else format(v, spec)
    m, d = a["monthly"], a["daily"]
    lines = [
        f"GAIN-TO-PAIN pooled n={a['trades']} "
        f"net=${a['net_pnl_usd']:.2f} "
        f"monthly_ratio={fmt(m['gain_to_pain'])} "
        f"months={m['n_periods']} losing_months="
        f"{m['n_losing_periods']} losing_sum="
        f"${m['losing_periods_sum_usd']:.2f}",
        f"  daily_ratio={fmt(d['gain_to_pain'])} "
        f"days_with_closes={d['n_periods']} losing_days="
        f"{d['n_losing_periods']} losing_sum="
        f"${d['losing_periods_sum_usd']:.2f}",
    ]
    if m["worst_period"]:
        lines.append(
            f"  worst_month={m['worst_period']['month']} "
            f"${m['worst_period']['net_pnl_usd']:.2f} "
            f"best_month={m['best_period']['month']} "
            f"${m['best_period']['net_pnl_usd']:.2f}")
    lines.append("  monthly_table: " + " ".join(
        f"{r['month']}=${r['net_pnl_usd']:.2f}"
        for r in m["table"]))
    return lines
