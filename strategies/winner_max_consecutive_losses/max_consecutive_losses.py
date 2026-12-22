"""Losing/winning streak anatomy of the winner book (batch 73).

Exit-time order. Losing trade: net<0; zero counts as non-loss
and breaks a losing streak (symmetrically for winning).
Longest streak, worst streak drawdown, streaks>=5, recovery
to pre-streak equity peak after the worst streak. Diagnostic
only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_max_consecutive_losses import risk as R

__all__ = ["analyze", "summary_lines", "streak_stats", "find_streaks"]

DAY_MS = 86_400_000.0


def find_streaks(pnl: np.ndarray, sign: int) -> list:
    """Maximal runs where sign*pnl > 0. sign=-1: losing streaks
    (net<0; zero breaks). sign=+1: winning (net>0; zero breaks).
    Each: {start, end (inclusive idx), length, pnl_usd}."""
    pnl = np.asarray(pnl, dtype=float)
    out, start = [], None
    for i, p in enumerate(pnl):
        if sign * p > 0:
            if start is None:
                start = i
        elif start is not None:
            out.append({"start": start, "end": i - 1,
                        "length": i - start,
                        "pnl_usd": float(pnl[start:i].sum())})
            start = None
    if start is not None:
        out.append({"start": start, "end": len(pnl) - 1,
                    "length": len(pnl) - start,
                    "pnl_usd": float(pnl[start:].sum())})
    return out


def _recovery(pnl: np.ndarray, exit_t: np.ndarray,
              streak: dict) -> dict:
    """Trades/days from worst-streak end until cumulative equity
    regains the peak reached at or before the streak start
    (baseline 0 included). Nulls if never within the window."""
    cum = np.concatenate([[0.0], np.cumsum(pnl)])  # cum[k]=equity after k trades
    peak = float(cum[:streak["start"] + 1].max())
    trough = float(cum[streak["end"] + 1])
    for k in range(streak["end"] + 2, len(cum)):
        if cum[k] >= peak:
            return {"pre_streak_peak_usd": peak,
                    "streak_end_equity_usd": trough,
                    "recovered": True,
                    "recovery_trades": int(k - (streak["end"] + 1)),
                    "recovery_days": float(
                        (exit_t[k - 1] - exit_t[streak["end"]]) / DAY_MS)}
    return {"pre_streak_peak_usd": peak,
            "streak_end_equity_usd": trough, "recovered": False,
            "recovery_trades": None, "recovery_days": None}


def streak_stats(pnl: np.ndarray, exit_t: np.ndarray) -> dict:
    pnl = np.asarray(pnl, dtype=float)
    exit_t = np.asarray(exit_t, dtype=float)
    losing = find_streaks(pnl, -1)
    winning = find_streaks(pnl, +1)
    longest_loss = max(losing, key=lambda s: s["length"], default=None)
    worst = min(losing, key=lambda s: s["pnl_usd"], default=None)
    longest_win = max(winning, key=lambda s: s["length"], default=None)
    out = {
        "trades": int(len(pnl)),
        "losing_trades": int((pnl < 0).sum()),
        "winning_trades": int((pnl > 0).sum()),
        "zero_trades": int((pnl == 0).sum()),
        "longest_losing_streak": int(longest_loss["length"])
            if longest_loss else 0,
        "longest_losing_streak_pnl_usd":
            float(longest_loss["pnl_usd"]) if longest_loss else 0.0,
        "worst_streak_drawdown_usd":
            float(-worst["pnl_usd"]) if worst else 0.0,
        "worst_streak_length": int(worst["length"]) if worst else 0,
        "worst_streak_pnl_usd": float(worst["pnl_usd"]) if worst else 0.0,
        "losing_streaks_ge5": int(sum(s["length"] >= 5 for s in losing)),
        "losing_streaks_total": int(len(losing)),
        "longest_winning_streak": int(longest_win["length"])
            if longest_win else 0,
        "longest_winning_streak_pnl_usd":
            float(longest_win["pnl_usd"]) if longest_win else 0.0,
        "best_streak_pnl_usd":
            float(max((s["pnl_usd"] for s in winning), default=0.0)),
        "winning_streaks_ge5": int(sum(s["length"] >= 5 for s in winning)),
        "winning_streaks_total": int(len(winning)),
    }
    if worst is not None and len(exit_t) == len(pnl) and len(pnl):
        out["recovery_after_worst_streak"] = _recovery(pnl, exit_t, worst)
    else:
        out["recovery_after_worst_streak"] = {
            "pre_streak_peak_usd": 0.0, "streak_end_equity_usd": 0.0,
            "recovered": True, "recovery_trades": 0,
            "recovery_days": 0.0}
    return out


def _sorted(trades: pd.DataFrame) -> pd.DataFrame:
    if not len(trades):
        return trades
    cols = [c for c in ("exit_t", "entry_t", "underlying", "coin")
            if c in trades.columns]
    return trades.sort_values(cols).reset_index(drop=True) if cols else trades


def _stats_of(t: pd.DataFrame) -> dict:
    pnl = t["net_pnl"].to_numpy(float) if len(t) else np.array([])
    exit_t = (t["exit_t"].to_numpy(float) if len(t)
              and "exit_t" in t.columns else np.array([]))
    return streak_stats(pnl, exit_t)


def analyze(trades: pd.DataFrame) -> dict:
    t = _sorted(trades)
    pooled = _stats_of(t)
    out = {"trades": int(len(t)),
           "total_net_pnl_usd": float(t["net_pnl"].sum()) if len(t) else 0.0,
           "convention": "exit order; net<0 losing, zero is non-loss "
                         "and breaks losing streaks (net>0 winning, "
                         "zero breaks winning streaks)",
           "pooled": pooled, "by_underlying": {}}
    if len(t) and "underlying" in t.columns:
        for slug, g in t.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = _stats_of(
                g.reset_index(drop=True))
    passes = bool(
        len(t) >= R.GATE_MIN_TRADES
        and pooled["longest_losing_streak"] <= R.GATE_MAX_LOSING_STREAK
        and pooled["worst_streak_drawdown_usd"]
            <= R.GATE_MAX_STREAK_DRAWDOWN_USD)
    out["gate"] = {
        "longest_losing_streak": pooled["longest_losing_streak"],
        "worst_streak_drawdown_usd": pooled["worst_streak_drawdown_usd"],
        "gate_max_losing_streak": R.GATE_MAX_LOSING_STREAK,
        "gate_max_streak_drawdown_usd": R.GATE_MAX_STREAK_DRAWDOWN_USD,
        "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if len(t) < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, s):
        r = s["recovery_after_worst_streak"]
        rec = (f"rec={r['recovery_trades']}tr/{r['recovery_days']:.1f}d"
               if r["recovered"] else "rec=never")
        return (f"STREAK {name} n={s['trades']} "
                f"longest_loss={s['longest_losing_streak']}"
                f"(${s['longest_losing_streak_pnl_usd']:.2f}) "
                f"worst_dd=${s['worst_streak_drawdown_usd']:.2f}"
                f"(len {s['worst_streak_length']}) "
                f"loss_ge5={s['losing_streaks_ge5']} {rec} "
                f"longest_win={s['longest_winning_streak']}"
                f"(${s['longest_winning_streak_pnl_usd']:.2f}) "
                f"win_ge5={s['winning_streaks_ge5']}")
    lines = [fmt("pooled", a["pooled"])]
    for slug, s in sorted(a["by_underlying"].items()):
        lines.append(fmt(slug, s))
    return lines
