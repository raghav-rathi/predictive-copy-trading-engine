"""Rolling daily-PnL correlation stability, dow vs hammer (batch 71).

Cumulative-equity-curve correlation is near-tautological (both
trend up in-sample) and is reported only as a do-not-use contrast.
The gated statistic is the distribution of rolling 30-calendar-day
Pearson correlations of daily realised PnL (zero-filled inactive
days; batch 68 used union days, +0.114). Diagnostic. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_equity_curve_correlation import risk as R

__all__ = ["analyze", "summary_lines", "daily_pnl"]


def daily_pnl(trades: pd.DataFrame) -> pd.DataFrame:
    """Daily net PnL per underlying, calendar-complete, zero-filled."""
    cols = list(R.UNDERLYINGS)
    if not len(trades):
        return pd.DataFrame(columns=cols, dtype=float)
    dates = pd.to_datetime(trades["exit_t"], unit="ms", utc=True).dt.normalize()
    df = pd.DataFrame({"date": dates.to_numpy(),
                       "underlying": trades["underlying"].to_numpy(),
                       "net_pnl": trades["net_pnl"].to_numpy(float)})
    piv = df.pivot_table(index="date", columns="underlying",
                         values="net_pnl", aggfunc="sum")
    idx = pd.date_range(piv.index.min(), piv.index.max(), freq="D", tz="UTC")
    return piv.reindex(idx).reindex(columns=cols).fillna(0.0)


def _pearson(x: np.ndarray, y: np.ndarray):
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def analyze(trades: pd.DataFrame) -> dict:
    daily = daily_pnl(trades)
    a, b = R.UNDERLYINGS
    out = {"trades": int(len(trades)), "calendar_days": int(len(daily)),
           "window_days": R.ROLLING_WINDOW_DAYS}
    if len(daily):
        x, y = daily[a].to_numpy(float), daily[b].to_numpy(float)
        out["daily_net_usd"] = {a: float(x.sum()), b: float(y.sum())}
        out["active_days"] = {a: int((x != 0).sum()), b: int((y != 0).sum()),
                              "both": int(((x != 0) & (y != 0)).sum())}
        out["full_sample_pearson_calendar_zero_filled"] = _pearson(x, y)
        both = (x != 0) & (y != 0)
        out["both_active_pearson"] = _pearson(x[both], y[both])
        union = (x != 0) | (y != 0)
        out["union_days"] = int(union.sum())
        out["union_day_pearson_batch68_method"] = _pearson(x[union], y[union])
        # Near-tautological: both cumulative curves trend up.
        out["cumulative_curve_pearson_DO_NOT_USE"] = _pearson(
            np.cumsum(x), np.cumsum(y))
        roll = daily[a].rolling(R.ROLLING_WINDOW_DAYS).corr(daily[b])
        valid = roll.dropna().to_numpy(float)
        out["rolling_windows_total"] = int(max(len(daily)
                                               - R.ROLLING_WINDOW_DAYS + 1, 0))
        out["rolling_windows_valid"] = int(len(valid))
        out["rolling_windows_nan_dropped"] = \
            out["rolling_windows_total"] - len(valid)
        if len(valid):
            pct = lambda q: float(np.percentile(valid, q))
            out["rolling"] = {
                "median_rho": float(np.median(valid)),
                "mean_rho": float(np.mean(valid)),
                "p10_rho": pct(10), "p25_rho": pct(25),
                "p75_rho": pct(75), "p90_rho": pct(90),
                "min_rho": float(valid.min()), "max_rho": float(valid.max()),
                "share_rho_gt_05": float(np.mean(valid > 0.5)),
                "share_rho_lt_0": float(np.mean(valid < 0)),
                "share_abs_rho_lt_03": float(np.mean(np.abs(valid) < 0.3)),
            }
    roll = out.get("rolling", {})
    gate = {"median_rho": roll.get("median_rho"),
            "max_median_rho": R.GATE_MAX_MEDIAN_RHO,
            "share_rho_gt_05": roll.get("share_rho_gt_05"),
            "max_share_rho_gt_05": R.GATE_MAX_SHARE_RHO_GT_05,
            "rolling_windows_valid": out.get("rolling_windows_valid", 0),
            "passes": bool(out.get("rolling_windows_valid", 0) >= 30
                           and roll.get("median_rho", 1) <= R.GATE_MAX_MEDIAN_RHO
                           and roll.get("share_rho_gt_05", 1)
                           <= R.GATE_MAX_SHARE_RHO_GT_05)}
    if not len(trades):
        gate["reason"] = "no trades"
    out["gate"] = gate
    return out


def summary_lines(a: dict) -> list:
    r = a.get("rolling", {})
    if not r:
        return ["CORR no rolling windows"]
    return [
        f"CORR calendar_days={a['calendar_days']} union={a['union_days']} "
        f"active dow={a['active_days']['day_of_week_effect']} "
        f"hammer={a['active_days']['hammer']} both={a['active_days']['both']} "
        f"full_rho={a['full_sample_pearson_calendar_zero_filled']:.3f} "
        f"union_rho={a['union_day_pearson_batch68_method']:.3f} "
        f"both_active_rho={a['both_active_pearson']:.3f} "
        f"cumulative_rho(DO_NOT_USE)={a['cumulative_curve_pearson_DO_NOT_USE']:.3f}",
        f"CORR rolling30 n={a['rolling_windows_valid']} "
        f"(nan_dropped={a['rolling_windows_nan_dropped']}) "
        f"median={r['median_rho']:.3f} mean={r['mean_rho']:.3f} "
        f"p10={r['p10_rho']:.3f} p25={r['p25_rho']:.3f} "
        f"p75={r['p75_rho']:.3f} p90={r['p90_rho']:.3f} "
        f"min={r['min_rho']:.3f} max={r['max_rho']:.3f} "
        f"share>0.5={100*r['share_rho_gt_05']:.1f}% "
        f"share<0={100*r['share_rho_lt_0']:.1f}% "
        f"share|rho|<0.3={100*r['share_abs_rho_lt_03']:.1f}%",
    ]
