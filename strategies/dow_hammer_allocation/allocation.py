"""Capital allocation between the two registry winners (batch 66).

Fixed dow/hammer weight grid + in-sample inverse-vol weights.
Trade PnLs scale linearly by weight/0.5 (fees too): no market
impact, no equity-feedback change — stated assumption, see
CALIBRATION.md. Exit-order maxDD on the $60k base understates
intra-trade MTM drawdown. Gate pre-registered in CALIBRATION.md
(fixed grid only; inverse-vol is in-sample, informational).
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.dow_hammer_allocation import risk as R
from strategies.winner_coin_split.coin_split import profit_factor

__all__ = ["analyze", "summary_lines", "allocation_metrics",
           "inverse_vol_weight"]

DOW, HAMMER = R.UNDERLYINGS


def _max_dd_usd(exit_ordered_pnl: np.ndarray) -> float:
    equity = R.BASE_EQUITY_USD + np.concatenate(
        [[0.0], np.cumsum(exit_ordered_pnl)])
    return float((np.maximum.accumulate(equity) - equity).max())


def allocation_metrics(trades: pd.DataFrame, dow_weight: float) -> dict:
    """Metrics for one dow/hammer split of the pooled trades."""
    tr = trades.sort_values("exit_t").reset_index(drop=True)
    scale = np.where(tr["underlying"].to_numpy() == DOW,
                     dow_weight / 0.5, (1.0 - dow_weight) / 0.5)
    net = tr["net_pnl"].to_numpy(float) * scale
    total = float(net.sum())
    max_dd = _max_dd_usd(net)
    span_years = max((int(tr["exit_t"].max()) - int(tr["exit_t"].min()))
                     / (365.25 * 86_400_000.0), 1e-9)
    trades_per_year = len(tr) / span_years
    std = float(net.std(ddof=1)) if len(net) > 1 else 0.0
    return {
        "dow_weight": float(dow_weight),
        "hammer_weight": float(1.0 - dow_weight),
        "trades": int(len(tr)),
        "net_pnl_usd": total,
        "gross_pnl_usd": float((tr["gross_pnl"].to_numpy(float) * scale).sum()),
        "total_fees_usd": float((tr["fees_usd"].to_numpy(float) * scale).sum()),
        "profit_factor": profit_factor(net),
        "expectancy_usd": float(net.mean()) if len(net) else 0.0,
        "max_dd_usd": max_dd,
        "max_dd_pct_of_base": 100.0 * max_dd / R.BASE_EQUITY_USD,
        "net_over_max_dd": total / max_dd if max_dd > 0 else float("inf"),
        "sharpe_ish": float(net.mean() / std * np.sqrt(trades_per_year))
        if std > 0 else 0.0,
    }


def inverse_vol_weight(trades: pd.DataFrame) -> dict:
    """In-sample inverse-vol dow weight from trade-net stdevs."""
    sds = {}
    for slug in R.UNDERLYINGS:
        x = trades.loc[trades["underlying"] == slug, "net_pnl"].to_numpy(float)
        sds[slug] = float(x.std(ddof=1)) if len(x) > 1 else 0.0
    inv = {s: (1.0 / sd if sd > 0 else 0.0) for s, sd in sds.items()}
    tot = sum(inv.values())
    return {"dow_weight": inv[DOW] / tot if tot > 0 else 0.5,
            "trade_net_stdev_usd": sds, "in_sample": True}


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades) == 0:
        return {"gate": {"passes": False, "reason": "no trades"}}
    grid = {f"{int(w * 100)}/{int((1 - w) * 100)}":
            allocation_metrics(trades, w) for w in R.DOW_WEIGHTS}
    base = grid[f"{int(R.BASELINE_DOW_WEIGHT * 100)}/"
                f"{int((1 - R.BASELINE_DOW_WEIGHT) * 100)}"]
    iv = inverse_vol_weight(trades)
    iv_metrics = allocation_metrics(trades, iv["dow_weight"])
    candidates = []
    for label, m in grid.items():
        if m["dow_weight"] == R.BASELINE_DOW_WEIGHT:
            continue
        ratio_gain = (m["net_over_max_dd"] / base["net_over_max_dd"] - 1.0
                      if base["net_over_max_dd"] > 0 else float("-inf"))
        net_change = (m["net_pnl_usd"] / base["net_pnl_usd"] - 1.0
                      if base["net_pnl_usd"] != 0 else float("-inf"))
        candidates.append({
            "label": label, "ratio_gain_pct": 100.0 * ratio_gain,
            "net_change_pct": 100.0 * net_change,
            "qualifies": bool(
                ratio_gain >= R.GATE_MIN_RATIO_IMPROVEMENT
                and net_change >= -R.GATE_MAX_NET_CUT)})
    gate = {
        "baseline_net_over_max_dd": base["net_over_max_dd"],
        "baseline_net_usd": base["net_pnl_usd"],
        "min_ratio_improvement_pct": 100.0 * R.GATE_MIN_RATIO_IMPROVEMENT,
        "max_net_cut_pct": 100.0 * R.GATE_MAX_NET_CUT,
        "candidates": candidates,
        "passes": bool(any(c["qualifies"] for c in candidates)),
    }
    return {"grid": grid, "inverse_vol": {**iv, "metrics": iv_metrics},
            "base_equity_usd": R.BASE_EQUITY_USD, "gate": gate}


def summary_lines(a: dict) -> list:
    lines = []
    for label, m in a["grid"].items():
        lines.append(
            f"ALLOC dow/hammer={label} net=${m['net_pnl_usd']:.2f} "
            f"PF={m['profit_factor']:.2f} exp=${m['expectancy_usd']:.2f} "
            f"maxDD=${m['max_dd_usd']:.2f} ({m['max_dd_pct_of_base']:.2f}%) "
            f"net/maxDD={m['net_over_max_dd']:.2f} "
            f"sharpe-ish={m['sharpe_ish']:.2f}")
    iv = a["inverse_vol"]
    m = iv["metrics"]
    lines.append(
        f"ALLOC inverse-vol (IN-SAMPLE) dow_w={iv['dow_weight']:.3f} "
        f"net=${m['net_pnl_usd']:.2f} PF={m['profit_factor']:.2f} "
        f"maxDD=${m['max_dd_usd']:.2f} net/maxDD={m['net_over_max_dd']:.2f} "
        f"sharpe-ish={m['sharpe_ish']:.2f}")
    return lines
