"""Drawdown duration of the pooled winner book (batch 70).

Daily realised-PnL equity curve on $60k book capital (6 books x
$10k): each closed trade's net_pnl lands on its UTC exit date,
every calendar day in the window is present (zero-filled when no
trade exits). Depth gets the headlines; this measures TIME —
longest underwater stretch, recovery time, % days underwater,
losing-day streaks, Ulcer index (RMS % drawdown). Diagnostic
only. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_drawdown_duration import risk as R

__all__ = ["analyze", "summary_lines", "daily_series"]

DAY_MS = 86_400_000


def daily_series(trades: pd.DataFrame, start_ms: int = R.START_MS,
                 end_ms: int = R.END_MS) -> pd.Series:
    """Zero-filled daily realised PnL, UTC exit date, full window."""
    first = pd.Timestamp(start_ms, unit="ms", tz="UTC").normalize()
    last = pd.Timestamp(end_ms - 1, unit="ms", tz="UTC").normalize()
    idx = pd.date_range(first, last, freq="D", tz="UTC")
    daily = pd.Series(0.0, index=idx)
    if len(trades):
        exits = pd.to_datetime(trades["exit_t"].astype("int64"), unit="ms", utc=True)
        grouped = trades["net_pnl"].groupby(exits.dt.normalize()).sum()
        daily = daily.add(grouped, fill_value=0.0).reindex(idx, fill_value=0.0)
    return daily


def _longest_run(mask: np.ndarray):
    """(length, start_idx, end_idx) of longest True run; end inclusive."""
    best = (0, None, None)
    start = None
    for i, v in enumerate(mask):
        if v and start is None:
            start = i
        if start is not None and (not v or i == len(mask) - 1):
            end = i if (v and i == len(mask) - 1) else i - 1
            if end - start + 1 > best[0]:
                best = (end - start + 1, start, end)
            start = None
    return best


def analyze(trades: pd.DataFrame, book_capital_usd: float = R.BOOK_CAPITAL_USD,
            start_ms: int = R.START_MS, end_ms: int = R.END_MS) -> dict:
    daily = daily_series(trades, start_ms, end_ms)
    pnl = daily.to_numpy(float)
    equity = book_capital_usd + np.cumsum(pnl)
    # Running peak including the starting capital as the initial peak.
    peak = np.maximum.accumulate(np.concatenate([[book_capital_usd], equity]))[1:]
    dd_usd = equity - peak
    dd_pct = np.where(peak > 0, 100.0 * dd_usd / peak, 0.0)
    underwater = equity < peak - 1e-9
    dates = [d.strftime("%Y-%m-%d") for d in daily.index]
    uw_len, uw_s, uw_e = _longest_run(underwater)
    lose_len, lose_s, lose_e = _longest_run(pnl < 0)
    trough = int(np.argmin(dd_usd)) if len(dd_usd) else None
    max_dd_usd = float(dd_usd[trough]) if trough is not None else 0.0
    peak_value = float(peak[trough]) if trough is not None else book_capital_usd
    # Peak date: last day at/before trough sitting on the peak value;
    # None means the peak is the starting capital itself.
    peak_idx = None
    if trough is not None:
        hits = [i for i in range(trough + 1) if abs(equity[i] - peak_value) < 1e-9]
        peak_idx = hits[-1] if hits else None
    recovery_idx = None
    if trough is not None and max_dd_usd < 0:
        after = [i for i in range(trough + 1, len(equity))
                 if equity[i] >= peak_value - 1e-9]
        recovery_idx = after[0] if after else None
    pct_uw = 100.0 * float(underwater.mean()) if len(underwater) else 0.0
    out = {
        "trades": int(len(trades)),
        "book_capital_usd": float(book_capital_usd),
        "days": int(len(daily)),
        "first_day": dates[0] if dates else None,
        "last_day": dates[-1] if dates else None,
        "active_days": int((pnl != 0).sum()),
        "zero_days": int((pnl == 0).sum()),
        "winning_days": int((pnl > 0).sum()),
        "losing_days": int((pnl < 0).sum()),
        "total_net_pnl_usd": float(pnl.sum()),
        "final_equity_usd": float(equity[-1]) if len(equity) else float(book_capital_usd),
        "return_on_book_capital_pct":
            100.0 * float(pnl.sum()) / book_capital_usd if book_capital_usd else 0.0,
        "best_day_usd": float(pnl.max()) if len(pnl) else 0.0,
        "best_day": dates[int(np.argmax(pnl))] if len(pnl) else None,
        "worst_day_usd": float(pnl.min()) if len(pnl) else 0.0,
        "worst_day": dates[int(np.argmin(pnl))] if len(pnl) else None,
        "max_drawdown_usd": max_dd_usd,
        "max_drawdown_pct": float(dd_pct[trough]) if trough is not None else 0.0,
        "max_dd_peak_usd": peak_value,
        "max_dd_peak_day": dates[peak_idx] if peak_idx is not None else None,
        "max_dd_trough_day": dates[trough] if trough is not None and max_dd_usd < 0 else None,
        "max_dd_recovery_day": dates[recovery_idx] if recovery_idx is not None else None,
        "days_peak_to_trough":
            (trough - peak_idx) if (trough is not None and peak_idx is not None and max_dd_usd < 0) else None,
        "days_trough_to_recovery":
            (recovery_idx - trough) if recovery_idx is not None else None,
        "days_peak_to_recovery":
            (recovery_idx - peak_idx) if (recovery_idx is not None and peak_idx is not None) else None,
        "max_dd_recovered": bool(recovery_idx is not None) if max_dd_usd < 0 else True,
        "days_underwater": int(underwater.sum()),
        "pct_days_underwater": pct_uw,
        "longest_underwater_days": int(uw_len),
        "longest_underwater_start": dates[uw_s] if uw_s is not None else None,
        "longest_underwater_end": dates[uw_e] if uw_e is not None else None,
        "longest_losing_day_streak": int(lose_len),
        "longest_losing_streak_start": dates[lose_s] if lose_s is not None else None,
        "longest_losing_streak_end": dates[lose_e] if lose_e is not None else None,
        "ulcer_index_pct": float(math.sqrt(float((dd_pct ** 2).mean()))) if len(dd_pct) else 0.0,
        "pain_index_pct": float(-dd_pct.mean()) if len(dd_pct) else 0.0,
        "mean_drawdown_pct": float(dd_pct.mean()) if len(dd_pct) else 0.0,
        "currently_underwater": bool(underwater[-1]) if len(underwater) else False,
    }
    gate = {"longest_underwater_days": int(uw_len),
            "max_underwater_days": R.GATE_MAX_UNDERWATER_DAYS,
            "pct_days_underwater": pct_uw,
            "max_pct_days_underwater": R.GATE_MAX_PCT_DAYS_UNDERWATER,
            "passes": bool(len(trades) > 0
                           and uw_len <= R.GATE_MAX_UNDERWATER_DAYS
                           and pct_uw <= R.GATE_MAX_PCT_DAYS_UNDERWATER)}
    if len(trades) == 0:
        gate["reason"] = "no trades"
    out["gate"] = gate
    return out


def summary_lines(a: dict) -> list:
    return [
        f"DD days={a['days']} active={a['active_days']} zero={a['zero_days']} "
        f"win_days={a['winning_days']} lose_days={a['losing_days']} "
        f"final=${a['final_equity_usd']:,.2f} ret={a['return_on_book_capital_pct']:.2f}%",
        f"DD maxDD=${a['max_drawdown_usd']:,.2f} ({a['max_drawdown_pct']:.2f}%) "
        f"peak={a['max_dd_peak_day']} trough={a['max_dd_trough_day']} "
        f"recovery={a['max_dd_recovery_day']} "
        f"peak->trough={a['days_peak_to_trough']}d trough->rec={a['days_trough_to_recovery']}d "
        f"peak->rec={a['days_peak_to_recovery']}d",
        f"DD underwater={a['days_underwater']}d ({a['pct_days_underwater']:.1f}%) "
        f"longest={a['longest_underwater_days']}d "
        f"[{a['longest_underwater_start']}..{a['longest_underwater_end']}] "
        f"lose_streak={a['longest_losing_day_streak']}d "
        f"ulcer={a['ulcer_index_pct']:.3f} pain={a['pain_index_pct']:.3f} "
        f"best={a['best_day']} ${a['best_day_usd']:.2f} worst={a['worst_day']} ${a['worst_day_usd']:.2f}",
    ]
