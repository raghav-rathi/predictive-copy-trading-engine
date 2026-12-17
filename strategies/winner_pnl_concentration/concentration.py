"""PnL concentration of the pooled winner book (batch 68).

Lorenz-style curve over pooled dow+hammer closed trades sorted
best-first: cumulative share of pooled net, trades needed to
reach half/all of net, Gini/HHI over winning trades, and net
after deleting the top trades. Diagnostic only — ex-post sort,
never a filter, never double-counted. Gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_pnl_concentration import risk as R

__all__ = ["analyze", "summary_lines", "gini", "herfindahl"]


def gini(values) -> float:
    """Gini coefficient of a non-negative sample (0 = equal)."""
    x = np.sort(np.asarray(values, dtype=float))
    x = x[x > 0]
    if len(x) == 0 or x.sum() == 0:
        return 0.0
    n = len(x)
    idx = np.arange(1, n + 1)
    return float((2.0 * (idx * x).sum()) / (n * x.sum()) - (n + 1) / n)


def herfindahl(values) -> float:
    """HHI of shares of the positive total (1/n .. 1)."""
    x = np.asarray(values, dtype=float)
    x = x[x > 0]
    if len(x) == 0 or x.sum() == 0:
        return 0.0
    shares = x / x.sum()
    return float((shares ** 2).sum())


def _trades_to(sorted_net: np.ndarray, target: float):
    if target <= 0:
        return None
    cum = np.cumsum(sorted_net)
    hit = np.nonzero(cum >= target)[0]
    return int(hit[0] + 1) if len(hit) else None


def analyze(trades: pd.DataFrame) -> dict:
    net = (np.sort(trades["net_pnl"].to_numpy(float))[::-1]
           if len(trades) else np.array([]))
    total = float(net.sum()) if len(net) else 0.0
    cum = np.cumsum(net) if len(net) else np.array([])

    def share(k):
        if not len(net) or total == 0:
            return 0.0
        return float(cum[min(k, len(net)) - 1] / total)

    top_k = {f"top_{k}": {"trades": int(min(k, len(net))),
                          "net_usd": float(cum[min(k, len(net)) - 1]) if len(net) else 0.0,
                          "share_of_net": share(k)}
             for k in R.TOP_K}
    top_frac = {}
    for frac in R.TOP_FRACS:
        k = max(1, int(round(frac * len(net)))) if len(net) else 0
        top_frac[f"top_{int(frac * 100)}pct"] = {
            "trades": int(k), "share_of_net": share(k) if k else 0.0}
    wins = net[net > 0]
    to_half = _trades_to(net, 0.5 * total)
    gate = {
        "top10_share_of_net": top_k["top_10"]["share_of_net"],
        "max_top10_share": R.GATE_MAX_TOP10_SHARE,
        "trades_to_half_net": to_half,
        "min_trades_to_half": R.GATE_MIN_TRADES_TO_HALF,
        "total_net_pnl_usd": total,
        "passes": bool(total > 0
                       and top_k["top_10"]["share_of_net"] <= R.GATE_MAX_TOP10_SHARE
                       and to_half is not None
                       and to_half >= R.GATE_MIN_TRADES_TO_HALF),
    }
    if total <= 0:
        gate["reason"] = "pooled net <= 0"
    return {
        "trades": int(len(net)),
        "total_net_pnl_usd": total,
        "total_gross_pnl_usd": float(trades["gross_pnl"].sum()) if len(trades) else 0.0,
        "total_fees_usd": float(trades["fees_usd"].sum()) if len(trades) else 0.0,
        "winning_trades": int(len(wins)),
        "gross_wins_usd": float(wins.sum()) if len(wins) else 0.0,
        "top_k": top_k,
        "top_frac": top_frac,
        "trades_to_half_net": to_half,
        "trades_to_full_net": _trades_to(net, total),
        "gini_wins": gini(net),
        "hhi_wins": herfindahl(net),
        "effective_wins": (1.0 / herfindahl(net)) if herfindahl(net) > 0 else 0.0,
        "net_ex_top": {f"ex_top_{k}": float(total - (cum[min(k, len(net)) - 1] if len(net) else 0.0))
                       for k in (5, 10, 20)},
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    lines = []
    for label, s in a["top_k"].items():
        lines.append(f"CONC {label}: trades={s['trades']} "
                     f"net=${s['net_usd']:.2f} share={100 * s['share_of_net']:.1f}%")
    for label, s in a["top_frac"].items():
        lines.append(f"CONC {label}: trades={s['trades']} "
                     f"share={100 * s['share_of_net']:.1f}%")
    lines.append(
        f"CONC trades_to_half={a['trades_to_half_net']} "
        f"trades_to_full={a['trades_to_full_net']} "
        f"gini_wins={a['gini_wins']:.3f} hhi_wins={a['hhi_wins']:.4f} "
        f"effective_wins={a['effective_wins']:.1f}/{a['winning_trades']} "
        f"ex_top10=${a['net_ex_top']['ex_top_10']:.2f} "
        f"total_net=${a['total_net_pnl_usd']:.2f}")
    return lines
