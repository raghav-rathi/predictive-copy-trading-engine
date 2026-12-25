"""Rolling Sharpe stability of the pooled winner book (batch 76).

Full-sample Sharpe (batch 75 print: 2.42 haircut) can hide long
stretches where the book bled. This asks whether risk-adjusted
performance was persistently positive: daily pooled PnL (sum of
closed-trade net_pnl by UTC exit date, zero-filled across every
UTC calendar day the window touches — 2026-03-14..2026-12-25,
287 days, first/last partial), converted to returns on a $30k
book, then rolling 60d and 90d Sharpe (mean/std, ddof=1,
annualised sqrt(365)), stepping 1 day. Windows overlap by
construction — a diagnostic on one trade set, never independent
capital, never double-counted. Gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_rolling_sharpe_stability import risk as R

__all__ = ["analyze", "summary_lines", "daily_pnl", "sharpe",
           "rolling_sharpe", "rolling_stats"]


def _window_days(start_ms: int, end_ms: int) -> pd.DatetimeIndex:
    """UTC calendar days the [start_ms, end_ms) window touches."""
    start = pd.Timestamp(start_ms, unit="ms", tz="UTC").floor("D")
    last = pd.Timestamp(end_ms - 1, unit="ms", tz="UTC").floor("D")
    return pd.date_range(start, last, freq="D", tz="UTC")


def daily_pnl(trades: pd.DataFrame, start_ms: int = R.START_MS,
              end_ms: int = R.END_MS) -> pd.Series:
    """Closed-trade net PnL by UTC exit date, zero-filled."""
    idx = _window_days(start_ms, end_ms)
    daily = pd.Series(0.0, index=idx)
    if len(trades) and "exit_t" in trades.columns:
        days = pd.to_datetime(trades["exit_t"], unit="ms",
                              utc=True).dt.floor("D")
        summed = trades.groupby(days)["net_pnl"].sum()
        daily = daily.add(summed.reindex(idx, fill_value=0.0),
                          fill_value=0.0)
    return daily


def sharpe(daily_net, base: float = R.BASE_EQUITY_USD) -> float:
    """Annualised Sharpe of daily PnL on `base` (sqrt(365), ddof=1).

    Degenerate zero-variance input: 0.0 if the mean is 0, else
    signed infinity (a constant nonzero daily PnL)."""
    x = np.asarray(daily_net, dtype=float)
    if len(x) < 2:
        return 0.0
    if float(np.ptp(x)) == 0.0:  # constant series (pre-scaling check)
        return 0.0 if x[0] == 0.0 else math.copysign(math.inf, x[0])
    r = x / base
    std = float(r.std(ddof=1))
    mean = float(r.mean())
    return float(mean / std * math.sqrt(R.DAYS_PER_YEAR))


def rolling_sharpe(daily: pd.Series, window: int) -> list:
    """Rolling `window`-day Sharpe, stepping 1 day."""
    values = daily.to_numpy(float)
    out = []
    for start in range(0, len(values) - window + 1):
        seg = values[start:start + window]
        s = sharpe(seg)
        out.append({
            "start_date": str(daily.index[start].date()),
            "end_date": str(daily.index[start + window - 1].date()),
            "sharpe": s,
            "net_pnl_usd": float(seg.sum()),
            "daily_mean_usd": float(seg.mean()),
            "daily_std_usd": float(seg.std(ddof=1)) if window > 1 else 0.0,
            "positive": bool(s > 0),
        })
    return out


def rolling_stats(daily: pd.Series, window: int) -> dict:
    windows = rolling_sharpe(daily, window)
    sharpes = np.array([w["sharpe"] for w in windows], dtype=float)
    n = int(len(windows))
    return {
        "window_days": int(window),
        "windows": n,
        "positive_windows": int(sum(w["positive"] for w in windows)),
        "frac_positive": (float((sharpes > 0).mean()) if n else 0.0),
        "min_sharpe": float(sharpes.min()) if n else None,
        "median_sharpe": float(np.median(sharpes)) if n else None,
        "max_sharpe": float(sharpes.max()) if n else None,
        "first_sharpe": windows[0]["sharpe"] if n else None,
        "last_sharpe": windows[-1]["sharpe"] if n else None,
        "window_series": windows,
    }


def analyze(trades: pd.DataFrame, start_ms: int = R.START_MS,
            end_ms: int = R.END_MS) -> dict:
    n = int(len(trades))
    daily = daily_pnl(trades, start_ms, end_ms)
    d = daily.to_numpy(float)
    rolling = {str(w): rolling_stats(daily, w)
               for w in R.ROLLING_WINDOWS_DAYS}
    gate_roll = rolling[str(R.GATE_WINDOW_DAYS)]
    frac = gate_roll["frac_positive"]
    passes = bool(n >= R.GATE_MIN_TRADES and gate_roll["windows"] > 0
                  and frac >= R.GATE_MIN_FRAC_POSITIVE)
    gate = {"window_days": R.GATE_WINDOW_DAYS,
            "windows": gate_roll["windows"],
            "frac_positive": frac,
            "gate_min_frac_positive": R.GATE_MIN_FRAC_POSITIVE,
            "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        gate["reason"] = "too few trades"
    elif gate_roll["windows"] == 0:
        gate["reason"] = "no full gate windows"
    return {"trades": n, "days": int(len(d)),
            "active_days": int((d != 0).sum()),
            "total_net_pnl_usd": float(d.sum()),
            "daily_mean_usd": float(d.mean()) if len(d) else 0.0,
            "daily_std_usd": float(d.std(ddof=1)) if len(d) > 1 else 0.0,
            "best_day_usd": float(d.max()) if len(d) else 0.0,
            "worst_day_usd": float(d.min()) if len(d) else 0.0,
            "base_equity_usd": R.BASE_EQUITY_USD,
            "full_sample_sharpe": sharpe(d),
            "rolling": rolling, "gate": gate}


def summary_lines(a: dict) -> list:
    lines = [f"ROLLSHARPE days={a['days']} active={a['active_days']} "
             f"net=${a['total_net_pnl_usd']:.2f} "
             f"dailyMean=${a['daily_mean_usd']:.2f} "
             f"dailyStd=${a['daily_std_usd']:.2f} "
             f"fullSharpe={a['full_sample_sharpe']:.3f}"]
    for w in R.ROLLING_WINDOWS_DAYS:
        s = a["rolling"][str(w)]
        lines.append(
            f"ROLLSHARPE {w}d windows={s['windows']} "
            f"fracPos={s['frac_positive']:.3f} "
            f"min={s['min_sharpe']:.3f} median={s['median_sharpe']:.3f} "
            f"max={s['max_sharpe']:.3f} last={s['last_sharpe']:.3f}")
    return lines
