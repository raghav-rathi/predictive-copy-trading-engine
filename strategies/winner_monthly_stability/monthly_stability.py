"""Exit-month stability of the pooled winner book (batch 67).

Question: is the pooled day_of_week_effect+hammer edge spread
across calendar time, or is it one lucky month carrying a flat
book? Partitions the SAME pooled closed trades by exit month
(UTC, from exit_t) — a diagnostic partition, never double-counted:
per-month nets sum to the pooled net.

Per month: trades, net, gross, fees, win rate, profit factor,
expectancy, and share of total net (month net / pooled net).
Gate pre-registered in CALIBRATION.md (haircut): >=70% of months
with >=10 trades are net-positive AND no single month (qualifying
or not) contributes >50% of total net. If pooled net <= 0 there
is no positive total to share and the gate fails closed.
Paper only.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from strategies.winner_coin_split.coin_split import profit_factor
from strategies.winner_monthly_stability import risk as R

__all__ = ["analyze", "summary_lines", "month_key", "monthly_breakdown"]


def month_key(exit_t_ms) -> str:
    """UTC calendar month of an exit timestamp, as 'YYYY-MM'."""
    return datetime.fromtimestamp(
        int(exit_t_ms) / 1000.0, tz=timezone.utc).strftime("%Y-%m")


def monthly_breakdown(trades: pd.DataFrame) -> dict:
    """Per-exit-month metrics, keyed 'YYYY-MM', chronological."""
    if len(trades) == 0:
        return {}
    tr = trades.copy()
    tr["_month"] = [month_key(t) for t in tr["exit_t"]]
    total_net = float(tr["net_pnl"].sum())
    out = {}
    for month in sorted(tr["_month"].unique()):
        g = tr[tr["_month"] == month]
        net = g["net_pnl"].to_numpy(float)
        month_net = float(net.sum())
        out[str(month)] = {
            "trades": int(len(g)),
            "net_pnl_usd": month_net,
            "gross_pnl_usd": float(g["gross_pnl"].sum()),
            "total_fees_usd": float(g["fees_usd"].sum()),
            "win_rate": float((net > 0).mean()),
            "profit_factor": profit_factor(net),
            "expectancy_usd": float(net.mean()),
            "share_of_total_net": (month_net / total_net
                                   if total_net != 0 else 0.0),
            "net_positive": bool(month_net > 0),
            "qualifies": bool(len(g) >= R.GATE_MIN_TRADES_PER_MONTH),
        }
    return out


def analyze(trades: pd.DataFrame) -> dict:
    months = monthly_breakdown(trades)
    total_net = float(trades["net_pnl"].sum()) if len(trades) else 0.0
    qualifying = {m: s for m, s in months.items() if s["qualifies"]}
    positive_qualifying = sum(1 for s in qualifying.values()
                              if s["net_positive"])
    frac_positive = (positive_qualifying / len(qualifying)
                     if qualifying else 0.0)
    max_share = (max(s["share_of_total_net"] for s in months.values())
                 if months else 0.0)
    max_month = (max(months, key=lambda m: months[m]["net_pnl_usd"])
                 if months else None)
    worst_month = (min(months, key=lambda m: months[m]["net_pnl_usd"])
                   if months else None)
    passes = bool(
        qualifying
        and total_net > 0
        and frac_positive >= R.GATE_MIN_FRAC_POSITIVE_MONTHS
        and max_share <= R.GATE_MAX_MONTH_SHARE_OF_NET)
    gate = {
        "min_trades_per_month": R.GATE_MIN_TRADES_PER_MONTH,
        "qualifying_months": int(len(qualifying)),
        "positive_qualifying_months": int(positive_qualifying),
        "frac_positive_qualifying": float(frac_positive),
        "min_frac_positive_qualifying": R.GATE_MIN_FRAC_POSITIVE_MONTHS,
        "max_month_share_of_total_net": float(max_share),
        "max_month": max_month,
        "max_allowed_month_share": R.GATE_MAX_MONTH_SHARE_OF_NET,
        "total_net_pnl_usd": total_net,
        "passes": passes,
    }
    if not months:
        gate["reason"] = "no trades"
    elif not qualifying:
        gate["reason"] = "no month with >=10 trades"
    elif total_net <= 0:
        gate["reason"] = "pooled net <= 0"
    return {
        "trades": int(len(trades)),
        "months_total": int(len(months)),
        "total_net_pnl_usd": total_net,
        "total_gross_pnl_usd": (float(trades["gross_pnl"].sum())
                                if len(trades) else 0.0),
        "total_fees_usd": (float(trades["fees_usd"].sum())
                           if len(trades) else 0.0),
        "by_month": months,
        "best_month": max_month,
        "worst_month": worst_month,
        "partition_net_check_usd": float(
            sum(s["net_pnl_usd"] for s in months.values()) - total_net),
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    lines = []
    for month, s in a["by_month"].items():
        lines.append(
            f"MONTH {month}: trades={s['trades']} "
            f"net=${s['net_pnl_usd']:.2f} gross=${s['gross_pnl_usd']:.2f} "
            f"fees=${s['total_fees_usd']:.2f} "
            f"win%={100 * s['win_rate']:.1f} PF={s['profit_factor']:.2f} "
            f"expectancy=${s['expectancy_usd']:.2f} "
            f"share={100 * s['share_of_total_net']:.1f}%"
            f"{'' if s['qualifies'] else ' (below 10-trade floor)'}")
    g = a["gate"]
    lines.append(
        f"MONTHLY qualifying={g['qualifying_months']} "
        f"positive={g['positive_qualifying_months']} "
        f"frac={g['frac_positive_qualifying']:.3f} "
        f"max_share={g['max_month_share_of_total_net']:.3f} "
        f"({g['max_month']}) total_net=${a['total_net_pnl_usd']:.2f}")
    return lines
