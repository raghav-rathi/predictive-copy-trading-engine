"""Daily realised-PnL correlation: dow vs hammer (batch 68).

Sums each underlying's closed-trade net PnL by exit date (UTC),
zero-fills the union calendar, and measures Pearson/Spearman
correlation plus the pooled-book diversification ratio.
Diagnostic on the same pooled trades. Gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd

from strategies.dow_hammer_daily_correlation import risk as R

__all__ = ["analyze", "summary_lines", "daily_series", "pearson", "spearman"]


def _day(exit_t_ms) -> str:
    return datetime.fromtimestamp(
        int(exit_t_ms) / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d")


def daily_series(trades: pd.DataFrame, underlying: str) -> dict:
    sub = trades[trades["underlying"] == underlying] if len(trades) else trades
    out = {}
    for t, pnl in zip(sub.get("exit_t", []), sub.get("net_pnl", [])):
        out[_day(t)] = out.get(_day(t), 0.0) + float(pnl)
    return out


def pearson(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or x.std() == 0 or y.std() == 0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def _ranks(v):
    order = np.argsort(np.argsort(v))
    return order.astype(float)


def spearman(x, y):
    if len(x) < 3:
        return None
    return pearson(_ranks(np.asarray(x, float)), _ranks(np.asarray(y, float)))


def analyze(trades: pd.DataFrame) -> dict:
    dow = daily_series(trades, "day_of_week_effect")
    ham = daily_series(trades, "hammer")
    days = sorted(set(dow) | set(ham))
    x = np.array([dow.get(d, 0.0) for d in days])
    y = np.array([ham.get(d, 0.0) for d in days])
    both = (x != 0) & (y != 0)
    rho = pearson(x, y)
    sd_x, sd_y = float(x.std(ddof=1)) if len(x) > 1 else 0.0, float(y.std(ddof=1)) if len(y) > 1 else 0.0
    sd_pool = float((x + y).std(ddof=1)) if len(x) > 1 else 0.0
    gate = {
        "pearson_rho_daily": rho,
        "max_abs_rho": R.GATE_MAX_ABS_RHO,
        "both_active_days": int(both.sum()),
        "min_both_active_days": R.GATE_MIN_BOTH_ACTIVE_DAYS,
        "passes": bool(rho is not None
                       and abs(rho) <= R.GATE_MAX_ABS_RHO
                       and int(both.sum()) >= R.GATE_MIN_BOTH_ACTIVE_DAYS),
    }
    if rho is None:
        gate["reason"] = "correlation undefined (too few days / zero variance)"
    return {
        "trades": int(len(trades)),
        "total_net_pnl_usd": float(trades["net_pnl"].sum()) if len(trades) else 0.0,
        "total_gross_pnl_usd": float(trades["gross_pnl"].sum()) if len(trades) else 0.0,
        "total_fees_usd": float(trades["fees_usd"].sum()) if len(trades) else 0.0,
        "calendar_days": int(len(days)),
        "dow_active_days": int((x != 0).sum()),
        "hammer_active_days": int((y != 0).sum()),
        "both_active_days": int(both.sum()),
        "neither_active_days": int(((x == 0) & (y == 0)).sum()),
        "dow_net_usd": float(x.sum()),
        "hammer_net_usd": float(y.sum()),
        "pearson_rho_daily": rho,
        "spearman_rho_daily": spearman(x, y),
        "pearson_rho_both_active": pearson(x[both], y[both]) if both.sum() >= 3 else None,
        "spearman_rho_both_active": spearman(x[both], y[both]) if both.sum() >= 3 else None,
        "daily_sd_dow_usd": sd_x,
        "daily_sd_hammer_usd": sd_y,
        "daily_sd_pooled_usd": sd_pool,
        "diversification_ratio": ((sd_x + sd_y) / sd_pool) if sd_pool > 0 else None,
        "same_sign_both_active_share": (
            float((np.sign(x[both]) == np.sign(y[both])).mean())
            if both.sum() else None),
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    def fmt(v):
        return "n/a" if v is None else f"{v:+.3f}"
    return [
        f"DAILYCORR days={a['calendar_days']} dow_active={a['dow_active_days']} "
        f"hammer_active={a['hammer_active_days']} both={a['both_active_days']} "
        f"dow_net=${a['dow_net_usd']:.2f} hammer_net=${a['hammer_net_usd']:.2f}",
        f"DAILYCORR pearson={fmt(a['pearson_rho_daily'])} "
        f"spearman={fmt(a['spearman_rho_daily'])} "
        f"pearson_both_active={fmt(a['pearson_rho_both_active'])} "
        f"spearman_both_active={fmt(a['spearman_rho_both_active'])} "
        f"same_sign_share={a['same_sign_both_active_share']}",
        f"DAILYCORR daily_sd dow=${a['daily_sd_dow_usd']:.2f} "
        f"hammer=${a['daily_sd_hammer_usd']:.2f} "
        f"pooled=${a['daily_sd_pooled_usd']:.2f} "
        f"diversification_ratio={a['diversification_ratio']}",
    ]
