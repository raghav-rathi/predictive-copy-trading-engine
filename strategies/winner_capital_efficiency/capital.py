"""Capital efficiency of the pooled winner book (batch 70).

How much notional churn buys the pooled net, and how hard the
$60k book capital (6 books x $10k) is worked. Notional derivation:
strategies/backtest.py trade rows carry qty, entry_px, exit_px, so
entry notional = qty*entry_px and exit notional = qty*exit_px
exactly; "traded notional" = entry+exit legs (both legs actually
trade). Cross-check: fees_usd = rate_per_side*(entry+exit notional)
in the harness, so fees/rate must reproduce traded notional.
Diagnostic only. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_capital_efficiency import risk as R

__all__ = ["analyze", "summary_lines"]


def _concurrency(trades, start_ms, end_ms):
    """Time-weighted concurrent entry-notional via an event sweep."""
    if not len(trades) or end_ms <= start_ms:
        return {"mean_concurrent_notional_usd": 0.0,
                "mean_concurrent_notional_deployed_usd": 0.0,
                "max_concurrent_notional_usd": 0.0,
                "mean_concurrent_positions": 0.0,
                "max_concurrent_positions": 0,
                "deployed_union_hours": 0.0}
    events = []  # (t, kind, d_notional, d_count); exits (kind 0) first
    for _, tr in trades.iterrows():
        notional = float(tr["qty"]) * float(tr["entry_px"])
        events.append((int(tr["entry_t"]), 1, notional, 1))
        events.append((int(tr["exit_t"]), 0, -notional, -1))
    events.sort(key=lambda e: (e[0], e[1]))
    cur_n = cur_c = 0.0
    max_n, max_c = 0.0, 0
    area_n = area_c = deployed_ms = 0.0
    prev = start_ms
    i = 0
    # Apply events at/before start, then sweep segment by segment.
    while i < len(events) and events[i][0] <= start_ms:
        cur_n += events[i][2]; cur_c += events[i][3]; i += 1
    max_n, max_c = max(max_n, cur_n), max(max_c, int(cur_c))
    while i < len(events):
        t = min(events[i][0], end_ms)
        if t > prev:
            area_n += cur_n * (t - prev)
            area_c += cur_c * (t - prev)
            if cur_c > 0:
                deployed_ms += t - prev
            prev = t
        if events[i][0] >= end_ms:
            break
        while i < len(events) and events[i][0] == t:
            cur_n += events[i][2]; cur_c += events[i][3]; i += 1
        max_n, max_c = max(max_n, cur_n), max(max_c, int(cur_c))
    if prev < end_ms:
        area_n += cur_n * (end_ms - prev)
        area_c += cur_c * (end_ms - prev)
        if cur_c > 0:
            deployed_ms += end_ms - prev
    span = float(end_ms - start_ms)
    return {"mean_concurrent_notional_usd": area_n / span,
            "mean_concurrent_notional_deployed_usd":
                (area_n / deployed_ms) if deployed_ms else 0.0,
            "max_concurrent_notional_usd": max_n,
            "mean_concurrent_positions": area_c / span,
            "max_concurrent_positions": max_c,
            "deployed_union_hours": deployed_ms / 3_600_000.0}


def analyze(trades: pd.DataFrame, book_capital_usd: float = R.BOOK_CAPITAL_USD,
            start_ms: int = R.START_MS, end_ms: int = R.END_MS,
            fee_rate_per_side: float | None = None) -> dict:
    n = int(len(trades))
    net = float(trades["net_pnl"].sum()) if n else 0.0
    gross = float(trades["gross_pnl"].sum()) if n else 0.0
    fees = float(trades["fees_usd"].sum()) if n else 0.0
    if n:
        entry_notional = (trades["qty"] * trades["entry_px"]).to_numpy(float)
        exit_notional = (trades["qty"] * trades["exit_px"]).to_numpy(float)
        hold_h = ((trades["exit_t"] - trades["entry_t"]) / 3_600_000.0).to_numpy(float)
    else:
        entry_notional = exit_notional = hold_h = np.array([])
    entry_total = float(entry_notional.sum())
    traded_total = float(entry_notional.sum() + exit_notional.sum())
    turnover = traded_total / book_capital_usd if book_capital_usd else 0.0
    net_bp = 10_000.0 * net / traded_total if traded_total else 0.0
    sum_hold_h = float(hold_h.sum())
    conc = _concurrency(trades, start_ms, end_ms) if n else _concurrency(trades, start_ms, end_ms)
    window_days = (end_ms - start_ms) / 86_400_000.0
    mean_conc = conc["mean_concurrent_notional_usd"]
    out = {
        "trades": n, "total_net_pnl_usd": net, "total_gross_pnl_usd": gross,
        "total_fees_usd": fees, "book_capital_usd": float(book_capital_usd),
        "entry_notional_usd": entry_total,
        "exit_notional_usd": float(exit_notional.sum()),
        "traded_notional_usd": traded_total,
        "mean_entry_notional_usd": float(entry_notional.mean()) if n else 0.0,
        "median_entry_notional_usd": float(np.median(entry_notional)) if n else 0.0,
        "turnover_x_book_capital": turnover,
        "entry_turnover_x_book_capital": entry_total / book_capital_usd if book_capital_usd else 0.0,
        "net_bp_per_traded_notional": net_bp,
        "gross_bp_per_traded_notional": 10_000.0 * gross / traded_total if traded_total else 0.0,
        "fees_bp_per_traded_notional": 10_000.0 * fees / traded_total if traded_total else 0.0,
        "net_bp_per_entry_notional": 10_000.0 * net / entry_total if entry_total else 0.0,
        "return_on_book_capital_pct": 100.0 * net / book_capital_usd if book_capital_usd else 0.0,
        "sum_hold_hours": sum_hold_h,
        "mean_hold_hours": float(hold_h.mean()) if n else 0.0,
        "median_hold_hours": float(np.median(hold_h)) if n else 0.0,
        "expectancy_usd_per_trade": net / n if n else 0.0,
        # Per position-day: overlapping holds double-count by design.
        "net_usd_per_position_day_deployed":
            net / (sum_hold_h / 24.0) if sum_hold_h else 0.0,
        "net_usd_per_union_deployed_day":
            net / (conc["deployed_union_hours"] / 24.0) if conc["deployed_union_hours"] else 0.0,
        "net_usd_per_calendar_day": net / window_days if window_days else 0.0,
        "window_days": window_days,
        **conc,
        # Annualised-ish efficiency vs capital actually at work.
        "net_pct_of_mean_concurrent_notional":
            100.0 * net / mean_conc if mean_conc else 0.0,
        "mean_concurrent_notional_pct_of_book":
            100.0 * mean_conc / book_capital_usd if book_capital_usd else 0.0,
    }
    if fee_rate_per_side:
        implied = fees / fee_rate_per_side
        out["fees_implied_traded_notional_usd"] = implied
        out["fees_implied_vs_qty_derived_ratio"] = implied / traded_total if traded_total else 0.0
    if n and "underlying" in trades.columns:
        out["by_underlying"] = {}
        for slug, g in trades.groupby("underlying"):
            e = float((g["qty"] * g["entry_px"]).sum())
            t_ = e + float((g["qty"] * g["exit_px"]).sum())
            out["by_underlying"][str(slug)] = {
                "trades": int(len(g)), "net_pnl_usd": float(g["net_pnl"].sum()),
                "traded_notional_usd": t_,
                "net_bp_per_traded_notional":
                    10_000.0 * float(g["net_pnl"].sum()) / t_ if t_ else 0.0}
    gate = {"net_bp_per_traded_notional": net_bp,
            "min_net_bp_per_notional": R.GATE_MIN_NET_BP_PER_NOTIONAL,
            "turnover_x_book_capital": turnover,
            "max_turnover_x": R.GATE_MAX_TURNOVER_X,
            "passes": bool(n > 0 and traded_total > 0
                           and net_bp >= R.GATE_MIN_NET_BP_PER_NOTIONAL
                           and turnover <= R.GATE_MAX_TURNOVER_X)}
    if n == 0:
        gate["reason"] = "no trades"
    out["gate"] = gate
    return out


def summary_lines(a: dict) -> list:
    return [
        f"CAP traded_notional=${a['traded_notional_usd']:,.2f} "
        f"(entry=${a['entry_notional_usd']:,.2f} exit=${a['exit_notional_usd']:,.2f}) "
        f"turnover={a['turnover_x_book_capital']:.2f}x book "
        f"(entry-only {a['entry_turnover_x_book_capital']:.2f}x) "
        f"net={a['net_bp_per_traded_notional']:.2f}bp/traded "
        f"gross={a['gross_bp_per_traded_notional']:.2f}bp fees={a['fees_bp_per_traded_notional']:.2f}bp "
        f"net_entry={a['net_bp_per_entry_notional']:.2f}bp",
        f"CAP hold sum={a['sum_hold_hours']:.1f}h mean={a['mean_hold_hours']:.2f}h "
        f"net/pos-day=${a['net_usd_per_position_day_deployed']:.2f} "
        f"net/union-day=${a['net_usd_per_union_deployed_day']:.2f} "
        f"net/cal-day=${a['net_usd_per_calendar_day']:.2f} "
        f"mean_conc_notional=${a['mean_concurrent_notional_usd']:,.2f} "
        f"({a['mean_concurrent_notional_pct_of_book']:.1f}% of book) "
        f"max_conc=${a['max_concurrent_notional_usd']:,.2f} "
        f"mean_pos={a['mean_concurrent_positions']:.2f} max_pos={a['max_concurrent_positions']} "
        f"deployed_union_h={a['deployed_union_hours']:.1f}",
    ]
