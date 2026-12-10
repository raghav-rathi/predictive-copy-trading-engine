"""Core overlay math (pure functions, no I/O).

All overlays act at the daily-return scaling level: the harness
sizes each book independently at $10k, so inverse-vol weights and
the drawdown throttle scale each book's daily equity return rather
than re-sizing individual trades. Documented approximation — the
intra-day path and per-trade sizing do not re-scale, compounding
is daily (see CALIBRATION.md).

Conventions:
- A "day" is a UTC calendar day, identified by its integer day
  index (ms // 86_400_000). Daily equity = last hourly MTM equity
  of the day; a daily return is dated by the day it ends on.
- Baseline portfolio daily return = mean of the book returns
  (equal $10k capital per book).
- Inverse-vol book weights sum to 1 across books (baseline 1/6
  each for 6 books); portfolio return = sum(weight * book return).
- Throttle exposure for a day depends only on prior days' equity
  (no lookahead).
"""

import math

import numpy as np
import pandas as pd

MS_PER_DAY = 86_400_000
VOL_WINDOW_DAYS = 30
THROTTLE_TRIGGER_DD = -0.10   # halve when prior-day DD < -10%
THROTTLE_RESTORE_DD = -0.05   # restore when prior-day DD > -5%
THROTTLE_EXPOSURE = 0.5


def day_index(t_ms) -> np.ndarray:
    return (np.asarray(t_ms, dtype=np.int64) // MS_PER_DAY)


def day_label(day_idx: int) -> str:
    return pd.to_datetime(int(day_idx) * MS_PER_DAY, unit="ms", utc=True).strftime("%Y-%m-%d")


def daily_equity(t_ms, equity) -> pd.Series:
    """Last equity observation per UTC day, indexed by day index."""
    s = pd.Series(np.asarray(equity, dtype=float), index=day_index(t_ms))
    return s.groupby(level=0).last().sort_index()


def daily_returns(daily_eq: pd.Series) -> pd.Series:
    """Day-over-day returns, dated by the ending day."""
    eq = daily_eq.to_numpy(dtype=float)
    rets = eq[1:] / eq[:-1] - 1.0
    return pd.Series(rets, index=daily_eq.index[1:])


def daily_log_returns_from_closes(t_ms, closes) -> pd.Series:
    """Daily log close returns per coin (last close of each UTC day)."""
    daily_close = daily_equity(t_ms, closes)
    c = daily_close.to_numpy(dtype=float)
    return pd.Series(np.log(c[1:] / c[:-1]), index=daily_close.index[1:])


def _weekday_mon0(day_idx: int) -> int:
    # 1970-01-01 (day 0) was a Thursday (Mon=0 -> 3).
    return (int(day_idx) + 3) % 7


def inverse_vol_weights(return_days, book_coins, coin_log_returns,
                        vol_window: int = VOL_WINDOW_DAYS) -> pd.DataFrame:
    """Weekly-rebalanced inverse-vol weights per book.

    ``return_days``: sorted day indices the weights apply to.
    ``book_coins``: coin per book (column order of the output).
    ``coin_log_returns``: dict coin -> Series of daily log returns
    indexed by day. At the first return day of each Mon-Sun week,
    weights are set from the trailing ``vol_window`` daily returns
    strictly before that day; until every coin has that much
    history, weights stay equal. Weights sum to 1 across books.
    """
    n_books = len(book_coins)
    equal = np.full(n_books, 1.0 / n_books)
    rows = []
    current = equal.copy()
    current_week = None
    for day in return_days:
        day = int(day)
        week_monday = day - _weekday_mon0(day)
        if week_monday != current_week:
            current_week = week_monday
            vols = []
            ready = True
            for coin in book_coins:
                hist = coin_log_returns[coin]
                hist = hist[hist.index < day].tail(vol_window)
                if len(hist) < vol_window:
                    ready = False
                    break
                vol = float(np.std(hist.to_numpy(dtype=float), ddof=1))
                if not np.isfinite(vol) or vol <= 0:
                    ready = False
                    break
                vols.append(vol)
            if ready:
                inv = 1.0 / np.asarray(vols, dtype=float)
                current = inv / inv.sum()
            else:
                current = equal.copy()
        rows.append(current.copy())
    return pd.DataFrame(rows, index=list(return_days),
                        columns=list(range(n_books)))


def throttle_exposure(baseline_returns: pd.Series,
                      trigger_dd: float = THROTTLE_TRIGGER_DD,
                      restore_dd: float = THROTTLE_RESTORE_DD,
                      throttled: float = THROTTLE_EXPOSURE) -> pd.Series:
    """Exposure multiplier per day from the throttled equity's own DD.

    Day 0 runs at full exposure. After each day, the throttled
    portfolio's drawdown decides the NEXT day's exposure: halve
    when DD < trigger, restore to 1.0 when DD > restore (hysteresis
    between the two). No lookahead: a day's exposure never sees
    that day's return.
    """
    rets = baseline_returns.to_numpy(dtype=float)
    exposure = np.ones(len(rets))
    equity = 1.0
    peak = 1.0
    current = 1.0
    for i, r in enumerate(rets):
        exposure[i] = current
        equity *= 1.0 + current * r
        peak = max(peak, equity)
        dd = equity / peak - 1.0
        if current == 1.0 and dd < trigger_dd:
            current = throttled
        elif current == throttled and dd > restore_dd:
            current = 1.0
    return pd.Series(exposure, index=baseline_returns.index)


def portfolio_metrics(daily_rets: pd.Series, start_capital: float) -> dict:
    """Net / Sharpe / maxDD / worst-week from daily portfolio returns."""
    rets = daily_rets.to_numpy(dtype=float)
    equity = start_capital * np.concatenate([[1.0], np.cumprod(1.0 + rets)])
    peak = np.maximum.accumulate(equity)
    max_dd_pct = float(np.min((equity - peak) / peak) * 100.0)
    sd = float(np.std(rets, ddof=1)) if len(rets) > 1 else 0.0
    sharpe = float(np.mean(rets) / sd * math.sqrt(365)) if sd > 0 else 0.0
    worst_week_pct = None
    worst_week_end = None
    if len(rets) >= 7:
        weekly = np.array([np.prod(1.0 + rets[i - 6:i + 1]) - 1.0
                           for i in range(6, len(rets))])
        j = int(np.argmin(weekly))
        worst_week_pct = float(weekly[j] * 100.0)
        worst_week_end = day_label(int(daily_rets.index[6 + j]))
    return {
        "net_pnl_usd": float(equity[-1] - start_capital),
        "end_equity_usd": float(equity[-1]),
        "sharpe_daily": sharpe,
        "max_dd_pct": max_dd_pct,
        "worst_week_pct": worst_week_pct,
        "worst_week_end": worst_week_end,
        "days": int(len(rets)),
    }


def evaluate_gate(baseline: dict, variant: dict) -> dict:
    """Pre-registered gate for one overlay variant (CALIBRATION.md).

    Pass only if maxDD improves >= 20% relative (drawdowns are
    negative percentages; improvement = 1 - |variant|/|baseline|)
    AND net retains >= 80% of baseline net.
    """
    base_dd = abs(baseline["max_dd_pct"])
    var_dd = abs(variant["max_dd_pct"])
    dd_improvement = (1.0 - var_dd / base_dd) if base_dd > 0 else 0.0
    net_retention = (
        variant["net_pnl_usd"] / baseline["net_pnl_usd"]
        if baseline["net_pnl_usd"] != 0 else 0.0
    )
    checks = {
        "maxdd_improvement_rel": float(dd_improvement),
        "net_retention": float(net_retention),
        "maxdd_improves_ge_20pct": bool(dd_improvement >= 0.20),
        "net_retains_ge_80pct": bool(net_retention >= 0.80),
    }
    checks["passes"] = bool(checks["maxdd_improves_ge_20pct"]
                            and checks["net_retains_ge_80pct"])
    return checks
