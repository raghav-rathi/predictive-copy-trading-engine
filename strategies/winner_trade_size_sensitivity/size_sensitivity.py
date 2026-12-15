"""Trade-size linearity / capacity check (batch 66).

Compares pooled-book metrics at 0.5x/1x/2x risk_frac. Under
perfect linearity net and expectancy scale with size, PF and
expectancy-per-deployed-dollar are invariant, and exit-order
maxDD as % of deployed base ($60k x scale) is invariant (as %
of fixed $60k it scales). Deviations come from equity-relative
compounding and the unchanged 3x leverage cap. This proves
harness-internal linearity only — NOT market impact or book
depth at size. Gate pre-registered in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_coin_split.coin_split import profit_factor
from strategies.winner_trade_size_sensitivity import risk as R

__all__ = ["analyze", "summary_lines", "scale_metrics"]


def scale_metrics(trades: pd.DataFrame, scale: float) -> dict:
    tr = trades.sort_values("exit_t").reset_index(drop=True)
    net = tr["net_pnl"].to_numpy(float)
    deployed = R.BASE_EQUITY_USD * scale
    equity = deployed + np.concatenate([[0.0], np.cumsum(net)])
    max_dd = float((np.maximum.accumulate(equity) - equity).max()) \
        if len(net) else 0.0
    total = float(net.sum())
    return {
        "scale": float(scale),
        "risk_frac": 0.01 * scale,
        "trades": int(len(tr)),
        "net_pnl_usd": total,
        "gross_pnl_usd": float(tr["gross_pnl"].sum()),
        "total_fees_usd": float(tr["fees_usd"].sum()),
        "profit_factor": profit_factor(net),
        "expectancy_usd": float(net.mean()) if len(net) else 0.0,
        "expectancy_per_deployed_dollar": (
            float(net.mean()) / deployed if len(net) else 0.0),
        "net_per_deployed_dollar": total / deployed,
        "max_dd_usd": max_dd,
        "max_dd_pct_of_deployed": 100.0 * max_dd / deployed,
        "max_dd_pct_of_fixed_60k": 100.0 * max_dd / R.BASE_EQUITY_USD,
        "mean_notional_usd": float(
            (tr["entry_px"] * tr["qty"]).mean()) if len(tr) else 0.0,
    }


def analyze(trades_by_scale: dict) -> dict:
    """trades_by_scale: {0.5: df, 1.0: df, 2.0: df} pooled trades."""
    if not trades_by_scale.get(1.0) is not None or \
            len(trades_by_scale.get(1.0, [])) == 0:
        return {"gate": {"passes": False, "reason": "no baseline trades"}}
    per = {f"{s}x": scale_metrics(trades_by_scale[s], s)
           for s in R.SCALES if s in trades_by_scale}
    base, dbl, half = per["1.0x"], per.get("2.0x"), per.get("0.5x")
    dev = {}
    for label, m, s in (("0.5x", half, 0.5), ("2.0x", dbl, 2.0)):
        if m is None:
            continue
        expected = s * base["net_pnl_usd"]
        dev[label] = {
            "expected_net_usd": expected,
            "net_deviation_pct": 100.0 * (m["net_pnl_usd"] / expected - 1.0)
            if expected != 0 else float("inf"),
            "pf_deviation": m["profit_factor"] - base["profit_factor"],
            "trade_count_delta": m["trades"] - base["trades"],
        }
    gate = {
        "net_deviation_pct_2x": dev.get("2.0x", {}).get("net_deviation_pct"),
        "max_net_deviation_pct": R.GATE_MAX_NET_DEVIATION_PCT,
        "pf_deviation_2x": dev.get("2.0x", {}).get("pf_deviation"),
        "max_pf_deviation": R.GATE_MAX_PF_DEVIATION,
        "passes": bool(
            dbl is not None
            and abs(dev["2.0x"]["net_deviation_pct"])
            <= R.GATE_MAX_NET_DEVIATION_PCT
            and abs(dev["2.0x"]["pf_deviation"]) <= R.GATE_MAX_PF_DEVIATION),
    }
    return {"per_scale": per, "deviations": dev, "gate": gate}


def summary_lines(a: dict) -> list:
    lines = []
    for label, m in a["per_scale"].items():
        lines.append(
            f"SIZE {label} risk_frac={m['risk_frac']:.3f} "
            f"trades={m['trades']} net=${m['net_pnl_usd']:.2f} "
            f"PF={m['profit_factor']:.3f} exp=${m['expectancy_usd']:.2f} "
            f"maxDD=${m['max_dd_usd']:.2f} "
            f"({m['max_dd_pct_of_deployed']:.2f}% deployed, "
            f"{m['max_dd_pct_of_fixed_60k']:.2f}% fixed60k) "
            f"mean_notional=${m['mean_notional_usd']:.0f}")
    for label, d in a["deviations"].items():
        lines.append(
            f"SIZE {label} net_dev={d['net_deviation_pct']:+.2f}% vs linear "
            f"PF_dev={d['pf_deviation']:+.3f} "
            f"trade_delta={d['trade_count_delta']:+d}")
    return lines
