"""Per-trade net-PnL distribution of the pooled winners (batch 67).

Moments are population moments (m_k = mean((x-mean)^k)): skew =
m3/m2^1.5, excess kurtosis = m4/m2^2 - 3. Std is the sample std
(ddof=1). Quantiles use linear interpolation. Top decile = largest
ceil(0.1*n) trades. Net bp uses entry notional entry_px*qty when the
harness recorded both. Gate pre-registered in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_return_moments import risk as R

__all__ = ["analyze", "distribution", "summary_lines"]

QUANTILES = (1, 5, 25, 75, 95, 99)


def distribution(x) -> dict:
    """Distribution stats for a 1-D sample; empty -> n=0 shell."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = int(len(x))
    if n == 0:
        return {"n": 0}
    mean = float(x.mean())
    d = x - mean
    m2 = float((d ** 2).mean())
    m3 = float((d ** 3).mean())
    m4 = float((d ** 4).mean())
    k = max(1, math.ceil(0.1 * n))
    top = np.sort(x)[-k:]
    total = float(x.sum())
    return {
        "n": n,
        "total": total,
        "mean_expectancy": mean,
        "median": float(np.median(x)),
        "std_sample": float(x.std(ddof=1)) if n > 1 else 0.0,
        "skew": float(m3 / m2 ** 1.5) if m2 > 0 else 0.0,
        "excess_kurtosis": float(m4 / m2 ** 2 - 3.0) if m2 > 0 else 0.0,
        "quantiles": {f"q{q}": float(np.percentile(x, q))
                      for q in QUANTILES},
        "worst": float(x.min()),
        "best": float(x.max()),
        "win_rate": float((x > 0).mean()),
        "top_decile_trades": int(k),
        "top_decile_sum": float(top.sum()),
        "top_decile_share_of_net": (float(top.sum() / total)
                                    if total != 0 else None),
    }


def _extreme(tr: pd.DataFrame, idx) -> dict:
    r = tr.loc[idx]
    out = {"net_pnl_usd": float(r["net_pnl"])}
    for col in ("underlying", "coin", "side", "exit_reason"):
        if col in tr.columns:
            out[col] = str(r[col])
    for col in ("entry_t", "exit_t"):
        if col in tr.columns:
            out[col] = int(r[col])
    if "entry_px" in tr.columns and "qty" in tr.columns:
        notional = float(r["entry_px"]) * float(r["qty"])
        out["notional_usd"] = notional
        out["net_bp"] = (float(r["net_pnl"]) / notional * 1e4
                         if notional > 0 else None)
    return out


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades) == 0:
        return {"gate": {"passes": False, "reason": "no trades"}}
    tr = trades.copy().reset_index(drop=True)
    usd = distribution(tr["net_pnl"].to_numpy(float))
    bp = None
    if "entry_px" in tr.columns and "qty" in tr.columns:
        notional = (tr["entry_px"].to_numpy(float)
                    * tr["qty"].to_numpy(float))
        ok = notional > 0
        if ok.any():
            bp = distribution(tr["net_pnl"].to_numpy(float)[ok]
                              / notional[ok] * 1e4)
            bp["trades_with_notional"] = int(ok.sum())
    worst_floor = (-R.GATE_WORST_TRADE_EXPECTANCY_MULT
                   * usd["mean_expectancy"])
    gate = {
        "skew": usd["skew"],
        "min_skew": R.GATE_MIN_SKEW,
        "skew_passes": bool(usd["skew"] >= R.GATE_MIN_SKEW),
        "excess_kurtosis": usd["excess_kurtosis"],
        "max_excess_kurtosis": R.GATE_MAX_EXCESS_KURTOSIS,
        "kurtosis_passes": bool(
            usd["excess_kurtosis"] <= R.GATE_MAX_EXCESS_KURTOSIS),
        "worst_trade_usd": usd["worst"],
        "expectancy_usd": usd["mean_expectancy"],
        "worst_trade_floor_usd": float(worst_floor),
        "worst_trade_passes": bool(usd["worst"] >= worst_floor),
    }
    gate["passes"] = bool(gate["skew_passes"]
                          and gate["kurtosis_passes"]
                          and gate["worst_trade_passes"])
    by_underlying = {}
    if "underlying" in tr.columns:
        for key, g in tr.groupby("underlying"):
            by_underlying[str(key)] = distribution(
                g["net_pnl"].to_numpy(float))
    return {
        "trades": int(len(tr)),
        "usd": usd,
        "net_bp_on_notional": bp,
        "worst_trade": _extreme(tr, tr["net_pnl"].idxmin()),
        "best_trade": _extreme(tr, tr["net_pnl"].idxmax()),
        "by_underlying_usd": by_underlying,
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    u = a["usd"]
    q = u["quantiles"]
    lines = [
        f"MOMENTS usd n={u['n']} net=${u['total']:.2f} "
        f"mean=${u['mean_expectancy']:.2f} median=${u['median']:.2f} "
        f"std=${u['std_sample']:.2f} skew={u['skew']:.3f} "
        f"exkurt={u['excess_kurtosis']:.3f} win%={100*u['win_rate']:.1f}",
        f"MOMENTS quantiles usd q1=${q['q1']:.2f} q5=${q['q5']:.2f} "
        f"q25=${q['q25']:.2f} q75=${q['q75']:.2f} q95=${q['q95']:.2f} "
        f"q99=${q['q99']:.2f} worst=${u['worst']:.2f} "
        f"best=${u['best']:.2f}",
        f"MOMENTS top_decile k={u['top_decile_trades']} "
        f"sum=${u['top_decile_sum']:.2f} "
        f"share_of_net={u['top_decile_share_of_net']}",
    ]
    if a.get("net_bp_on_notional"):
        b = a["net_bp_on_notional"]
        lines.append(
            f"MOMENTS bp mean={b['mean_expectancy']:.2f}bp "
            f"median={b['median']:.2f}bp std={b['std_sample']:.2f}bp "
            f"skew={b['skew']:.3f} exkurt={b['excess_kurtosis']:.3f} "
            f"worst={b['worst']:.2f}bp best={b['best']:.2f}bp")
    for key, s in a["by_underlying_usd"].items():
        lines.append(
            f"MOMENTS {key}: n={s['n']} mean=${s['mean_expectancy']:.2f} "
            f"median=${s['median']:.2f} skew={s['skew']:.3f} "
            f"exkurt={s['excess_kurtosis']:.3f} worst=${s['worst']:.2f} "
            f"best=${s['best']:.2f}")
    return lines
