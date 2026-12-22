"""Heteroskedasticity of pooled winner per-trade PnL (batch 73).

Batch 72's HAC inference pools one long-run variance. Here:
per-trade net PnL variance by UTC exit month / coin / underlying,
max/min variance ratios, and Levene (mean-centred) +
Brown-Forsythe (median-centred) tests across gate months
(n>=15). F p-values via the regularized incomplete beta
function (continued fraction; no scipy). Diagnostic only; gate
in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from strategies.winner_heteroskedasticity import risk as R

__all__ = ["analyze", "summary_lines", "group_stats", "variance_ratio",
           "levene_test", "f_survival", "regularized_beta"]


# --- regularized incomplete beta (Numerical Recipes betacf) ---

def _betacf(a: float, b: float, x: float) -> float:
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, 201):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / (c if abs(c) > 1e-300 else 1e-300)
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / (c if abs(c) > 1e-300 else 1e-300)
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-14:
            break
    return h


def regularized_beta(x: float, a: float, b: float) -> float:
    """I_x(a, b), the regularized incomplete beta function."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def f_survival(f_stat: float, df1: float, df2: float) -> float:
    """P(F > f_stat) for F ~ F(df1, df2)."""
    if f_stat <= 0.0 or df1 <= 0 or df2 <= 0:
        return 1.0
    x = df2 / (df2 + df1 * f_stat)
    return float(regularized_beta(x, df2 / 2.0, df1 / 2.0))


def levene_test(groups: list, center: str = "median") -> dict:
    """Levene / Brown-Forsythe: one-way ANOVA F on |x - centre_i|."""
    gs = [np.asarray(g, dtype=float) for g in groups if len(g) >= 2]
    k = len(gs)
    n = sum(len(g) for g in gs)
    if k < 2 or n <= k:
        return {"f_stat": 0.0, "df1": max(k - 1, 0), "df2": max(n - k, 0),
                "p_value": 1.0, "groups": k, "n": int(n)}
    fn = np.median if center == "median" else np.mean
    z = [np.abs(g - fn(g)) for g in gs]
    z_all = np.concatenate(z)
    grand = z_all.mean()
    ss_between = sum(len(zi) * (zi.mean() - grand) ** 2 for zi in z)
    ss_within = sum(float(((zi - zi.mean()) ** 2).sum()) for zi in z)
    df1, df2 = k - 1, n - k
    if ss_within <= 0.0:
        f_stat = float("inf") if ss_between > 0 else 0.0
    else:
        f_stat = (ss_between / df1) / (ss_within / df2)
    p = 0.0 if math.isinf(f_stat) else f_survival(f_stat, df1, df2)
    return {"f_stat": float(f_stat), "df1": int(df1), "df2": int(df2),
            "p_value": float(p), "groups": k, "n": int(n)}


def group_stats(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    var = float(x.var(ddof=1)) if n > 1 else 0.0
    return {"trades": n, "mean_usd": float(x.mean()) if n else 0.0,
            "variance_usd2": var, "std_usd": math.sqrt(var),
            "net_pnl_usd": float(x.sum()) if n else 0.0}


def variance_ratio(stats: dict) -> dict:
    """max/min variance over groups with n>=2 and variance>0."""
    elig = {k: v for k, v in stats.items()
            if v["trades"] >= 2 and v["variance_usd2"] > 0}
    if len(elig) < 2:
        return {"ratio": None, "max_group": None, "min_group": None,
                "groups": len(elig)}
    hi = max(elig, key=lambda k: elig[k]["variance_usd2"])
    lo = min(elig, key=lambda k: elig[k]["variance_usd2"])
    return {"ratio": float(elig[hi]["variance_usd2"]
                           / elig[lo]["variance_usd2"]),
            "max_group": hi, "min_group": lo, "groups": len(elig)}


def _month_key(exit_t_ms: int) -> str:
    return datetime.fromtimestamp(exit_t_ms / 1000.0,
                                  tz=timezone.utc).strftime("%Y-%m")


def _grouped(trades: pd.DataFrame, keys) -> tuple[dict, dict]:
    stats, arrays = {}, {}
    for key, g in zip(keys, trades["net_pnl"].to_numpy(float)):
        arrays.setdefault(str(key), []).append(g)
    for key in sorted(arrays):
        stats[key] = group_stats(np.array(arrays[key]))
    return stats, {k: np.array(v) for k, v in arrays.items()}


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    out = {"trades": n,
           "total_net_pnl_usd": float(trades["net_pnl"].sum()) if n else 0.0}
    if n and "exit_t" in trades.columns:
        months = [_month_key(int(t)) for t in trades["exit_t"]]
    else:
        months = ["unknown"] * n
    by_month, month_arrays = _grouped(trades, months) if n else ({}, {})
    out["by_month"] = by_month
    gate_months = {k: v for k, v in by_month.items()
                   if v["trades"] >= R.MIN_MONTH_TRADES}
    out["gate_months"] = sorted(gate_months)
    out["month_variance_ratio_all"] = variance_ratio(by_month)
    out["month_variance_ratio_gate"] = variance_ratio(gate_months)
    gate_groups = [month_arrays[k] for k in sorted(gate_months)]
    out["brown_forsythe"] = levene_test(gate_groups, center="median")
    out["levene"] = levene_test(gate_groups, center="mean")
    for col, name in (("coin", "by_coin"), ("underlying", "by_underlying")):
        if n and col in trades.columns:
            stats, _ = _grouped(trades, trades[col].astype(str))
        else:
            stats = {}
        out[name] = stats
        out[f"{name}_variance_ratio"] = variance_ratio(stats)
    ratio = out["month_variance_ratio_gate"]["ratio"]
    bf_p = out["brown_forsythe"]["p_value"]
    passes = bool(n >= R.GATE_MIN_TRADES and len(gate_months) >= 2
                  and ratio is not None
                  and ratio <= R.GATE_MAX_VARIANCE_RATIO
                  and bf_p >= R.GATE_MIN_BF_P)
    out["gate"] = {"monthly_variance_ratio": ratio,
                   "brown_forsythe_p": bf_p,
                   "gate_months": len(gate_months),
                   "min_month_trades": R.MIN_MONTH_TRADES,
                   "gate_max_variance_ratio": R.GATE_MAX_VARIANCE_RATIO,
                   "gate_min_bf_p": R.GATE_MIN_BF_P,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    elif len(gate_months) < 2:
        out["gate"]["reason"] = "fewer than 2 gate-eligible months"
    return out


def summary_lines(a: dict) -> list:
    vr = a["month_variance_ratio_gate"]
    bf, lev = a["brown_forsythe"], a["levene"]
    lines = [
        f"HETERO months(gate n>={R.MIN_MONTH_TRADES})="
        f"{','.join(a['gate_months'])} var_ratio="
        f"{vr['ratio']:.2f} (max {vr['max_group']} / min {vr['min_group']})"
        if vr["ratio"] is not None else "HETERO no gate months",
        f"HETERO brown_forsythe F={bf['f_stat']:.2f} "
        f"df=({bf['df1']},{bf['df2']}) p={bf['p_value']:.4f}; "
        f"levene F={lev['f_stat']:.2f} p={lev['p_value']:.4f}",
    ]
    for name in ("by_coin", "by_underlying"):
        r = a[f"{name}_variance_ratio"]
        if r["ratio"] is not None:
            lines.append(f"HETERO {name} var_ratio={r['ratio']:.2f} "
                         f"(max {r['max_group']} / min {r['min_group']})")
    for m in sorted(a["by_month"]):
        s = a["by_month"][m]
        lines.append(f"HETERO month {m} n={s['trades']} "
                     f"mean=${s['mean_usd']:.2f} std=${s['std_usd']:.2f} "
                     f"net=${s['net_pnl_usd']:.2f}")
    return lines
