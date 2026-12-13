"""Tail anatomy of the pooled dow+hammer winners (batch 64).

Question: are the winners' tails bounded relative to their edge,
or does a handful of trades/days carry the loss side? Diagnostics
on the same pooled closed trades + pooled daily equity curve
(winner_coin_split book, extended window): worst-10 share of
gross losses, CVaR95/CVaR99 per trade, max single-day loss,
skew/excess kurtosis of trade PnL, downside deviation / Sortino
on daily returns, gain-to-pain ratio.

Gate (pre-registered in CALIBRATION.md, haircut 9bp primary):
PASS only if CVaR95 per trade > -3x expectancy AND worst-10
share of gross losses < 40%. Taker 11bp is sensitivity only.
One trade set, diagnostic only — never double-count. Paper only.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone

import numpy as np
import pandas as pd

__all__ = ["cvar", "worst_k_share", "skew_kurtosis", "trade_tail",
           "daily_equity_stats", "evaluate_gate"]


def cvar(pnls, alpha: float) -> dict:
    """CVaR_alpha per trade: mean of worst k, k=ceil((1-a)*n)>=1."""
    x = np.sort(np.asarray(pnls, dtype=float))
    n = len(x)
    if n == 0:
        return {"alpha": alpha, "k": 0, "cvar_usd": 0.0,
                "var_threshold_usd": 0.0}
    k = max(1, math.ceil((1.0 - alpha) * n - 1e-9))
    return {"alpha": alpha, "k": int(k),
            "cvar_usd": float(x[:k].mean()),
            "var_threshold_usd": float(x[k - 1])}


def worst_k_share(pnls, k: int = 10) -> dict:
    """Worst-k losses as share of gross losses (sum |losing PnL|)."""
    x = np.sort(np.asarray(pnls, dtype=float))
    gross_loss = float(-x[x < 0].sum())
    worst = x[:k]
    worst_loss = float(-worst[worst < 0].sum())
    return {"k": int(k), "worst_k_loss_usd": worst_loss,
            "gross_loss_usd": gross_loss,
            "share": worst_loss / gross_loss if gross_loss > 0 else 0.0,
            "worst_trade_usd": float(x[0]) if len(x) else 0.0,
            "best_trade_usd": float(x[-1]) if len(x) else 0.0}


def skew_kurtosis(pnls) -> dict:
    """Population skew and Fisher excess kurtosis of trade PnL."""
    x = np.asarray(pnls, dtype=float)
    if len(x) == 0 or x.std() == 0:
        return {"skew": 0.0, "excess_kurtosis": 0.0, "std_usd": 0.0}
    z = (x - x.mean()) / x.std()  # population std (ddof=0)
    return {"skew": float((z ** 3).mean()),
            "excess_kurtosis": float((z ** 4).mean() - 3.0),
            "std_usd": float(x.std())}


def trade_tail(trades: pd.DataFrame) -> dict:
    """Trade-level tail metrics; expects net/gross/fees columns."""
    n = len(trades)
    if n == 0:
        return {"trades": 0, "net_pnl_usd": 0.0, "gross_pnl_usd": 0.0,
                "total_fees_usd": 0.0, "expectancy_usd": 0.0,
                "win_rate": 0.0, "cvar95": cvar([], 0.95),
                "cvar99": cvar([], 0.99), "worst10": worst_k_share([]),
                **skew_kurtosis([])}
    net = trades["net_pnl"].to_numpy(float)
    return {
        "trades": int(n),
        "win_rate": float((net > 0).mean()),
        "net_pnl_usd": float(net.sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "expectancy_usd": float(net.mean()),
        "median_trade_usd": float(np.median(net)),
        "cvar95": cvar(net, 0.95),
        "cvar99": cvar(net, 0.99),
        "worst10": worst_k_share(net, 10),
        **skew_kurtosis(net),
    }


def _iso_day(t_ms: int) -> str:
    return datetime.fromtimestamp(t_ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%d")


def daily_equity_stats(timestamps_ms, equity, trades=None) -> dict:
    """Daily (UTC) equity stats from a pooled mark-to-market curve.

    Daily equity = last bar of each UTC day; returns close-to-close
    (first day dropped). Sortino/downside deviation at MAR 0,
    annualised x sqrt(365). Gain-to-pain on daily returns.
    """
    t = np.asarray(timestamps_ms, dtype=np.int64)
    eq = np.asarray(equity, dtype=float)
    if len(t) == 0:
        return {"days": 0}
    days = t // 86_400_000
    daily_eq, daily_day = [], []
    for d in np.unique(days):
        daily_eq.append(eq[days == d][-1])
        daily_day.append(int(d))
    daily_eq = np.asarray(daily_eq)
    pnl = np.diff(daily_eq)
    rets = pnl / daily_eq[:-1]
    downside = float(np.sqrt((np.minimum(rets, 0.0) ** 2).mean())) \
        if len(rets) else 0.0
    neg = float(rets[rets < 0].sum())
    i_min = int(np.argmin(pnl)) if len(pnl) else 0
    out = {
        "days": int(len(daily_eq)),
        "return_days": int(len(rets)),
        "start_equity_usd": float(daily_eq[0]),
        "end_equity_usd": float(daily_eq[-1]),
        "mean_daily_return": float(rets.mean()) if len(rets) else 0.0,
        "std_daily_return": float(rets.std(ddof=1)) if len(rets) > 1 else 0.0,
        "downside_deviation_daily": downside,
        "downside_deviation_annualised": downside * math.sqrt(365),
        "sortino_annualised": (float(rets.mean() / downside * math.sqrt(365))
                               if downside > 0 else 0.0),
        "gain_to_pain": float(rets.sum() / abs(neg)) if neg < 0 else 0.0,
        "positive_day_share": float((rets > 0).mean()) if len(rets) else 0.0,
        "max_single_day_loss_usd": float(pnl[i_min]) if len(pnl) else 0.0,
        "max_single_day_loss_pct": float(rets[i_min] * 100) if len(rets) else 0.0,
        "max_single_day_loss_date": _iso_day(daily_day[i_min + 1] * 86_400_000)
        if len(pnl) else None,
        "best_day_pnl_usd": float(pnl.max()) if len(pnl) else 0.0,
    }
    if trades is not None and len(trades) and "exit_t" in trades.columns:
        exit_day = trades["exit_t"].to_numpy(np.int64) // 86_400_000
        by_day = pd.Series(trades["net_pnl"].to_numpy(float)).groupby(
            exit_day).sum()
        out["worst_exit_day_realised_usd"] = float(by_day.min())
        out["worst_exit_day_date"] = _iso_day(int(by_day.idxmin()) * 86_400_000)
        out["best_exit_day_realised_usd"] = float(by_day.max())
    return out


def evaluate_gate(tail: dict, cvar_mult: float = 3.0,
                  share_max: float = 0.40) -> dict:
    """Pre-registered gate; fails closed on empty/degenerate input."""
    exp = tail.get("expectancy_usd", 0.0)
    cv = tail.get("cvar95", {}).get("cvar_usd", 0.0)
    share = tail.get("worst10", {}).get("share", 1.0)
    cond_cvar = bool(tail.get("trades", 0) > 0 and cv > -cvar_mult * exp)
    cond_share = bool(tail.get("trades", 0) > 0 and share < share_max)
    return {
        "expectancy_usd": exp,
        "cvar95_usd": cv,
        "cvar95_floor_usd": -cvar_mult * exp,
        "cvar95_gt_minus_3x_expectancy": cond_cvar,
        "worst10_share_of_gross_losses": share,
        "worst10_share_lt_40pct": cond_share,
        "passes": bool(cond_cvar and cond_share),
    }
