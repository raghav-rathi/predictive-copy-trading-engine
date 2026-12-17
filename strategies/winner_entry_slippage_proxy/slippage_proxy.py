"""Entry slippage proxy for the pooled winner book (batch 68).

Signed next-bar-open move vs entry-bar close, in bp, positive =
adverse to the entry side. Tests whether the 3bp/side haircut
budget is honest. Diagnostic only. Gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_entry_slippage_proxy import risk as R

__all__ = ["analyze", "summary_lines", "adverse_bp", "trade_slippage"]


def adverse_bp(side: str, entry_close: float, next_open: float) -> float:
    sign = 1.0 if str(side).lower().startswith("long") else -1.0
    return sign * (next_open / entry_close - 1.0) * 10_000.0


def trade_slippage(trades: pd.DataFrame, candles: dict) -> pd.DataFrame:
    """One row per trade with a next bar: adverse_bp + labels."""
    rows = []
    lookup = {}
    for coin, df in candles.items():
        lookup[coin] = {int(t): (float(c), float(o))
                        for t, c, o in zip(df["t"], df["c"], df["o"])}
    for _, tr in trades.iterrows():
        coin = tr["coin"]
        entry_t = int(tr["entry_t"])
        nxt_t = entry_t + 3_600_000
        bars = lookup.get(coin, {})
        if entry_t not in bars or nxt_t not in bars:
            rows.append({"underlying": tr["underlying"], "coin": coin,
                         "side": tr["side"], "adverse_bp": np.nan})
            continue
        entry_close = bars[entry_t][0]
        next_open = bars[nxt_t][1]
        rows.append({"underlying": tr["underlying"], "coin": coin,
                     "side": tr["side"],
                     "adverse_bp": adverse_bp(tr["side"], entry_close, next_open)})
    return pd.DataFrame(rows)


def _stats(values: np.ndarray) -> dict:
    v = values[~np.isnan(values)]
    if len(v) == 0:
        return {"n": 0, "mean_bp": None, "median_bp": None,
                "p90_bp": None, "p99_bp": None,
                "share_gt_3bp": None, "share_gt_9bp": None}
    return {
        "n": int(len(v)),
        "mean_bp": float(v.mean()),
        "median_bp": float(np.median(v)),
        "p90_bp": float(np.percentile(v, 90)),
        "p99_bp": float(np.percentile(v, 99)),
        "share_gt_3bp": float((v > 3.0).mean()),
        "share_gt_9bp": float((v > 9.0).mean()),
    }


def analyze(trades: pd.DataFrame, candles: dict) -> dict:
    slip = trade_slippage(trades, candles) if len(trades) else pd.DataFrame(
        columns=["underlying", "coin", "side", "adverse_bp"])
    overall = _stats(slip["adverse_bp"].to_numpy(float)) if len(slip) else _stats(np.array([]))
    by_underlying = {}
    by_coin = {}
    if len(slip):
        for label, group in slip.groupby("underlying"):
            by_underlying[str(label)] = _stats(group["adverse_bp"].to_numpy(float))
        for label, group in slip.groupby("coin"):
            by_coin[str(label)] = _stats(group["adverse_bp"].to_numpy(float))
    gate = {
        "mean_adverse_bp": overall["mean_bp"],
        "max_mean_adverse_bp": R.GATE_MAX_MEAN_ADVERSE_BP,
        "p90_adverse_bp": overall["p90_bp"],
        "max_p90_adverse_bp": R.GATE_MAX_P90_ADVERSE_BP,
        "passes": bool(overall["mean_bp"] is not None
                       and overall["mean_bp"] <= R.GATE_MAX_MEAN_ADVERSE_BP
                       and overall["p90_bp"] <= R.GATE_MAX_P90_ADVERSE_BP),
    }
    if overall["n"] == 0:
        gate["reason"] = "no trades with a next bar"
    return {
        "trades": int(len(trades)),
        "total_net_pnl_usd": float(trades["net_pnl"].sum()) if len(trades) else 0.0,
        "total_gross_pnl_usd": float(trades["gross_pnl"].sum()) if len(trades) else 0.0,
        "total_fees_usd": float(trades["fees_usd"].sum()) if len(trades) else 0.0,
        "trades_with_next_bar": overall["n"],
        "trades_excluded_no_next_bar": int(len(trades) - overall["n"]),
        "overall": overall,
        "by_underlying": by_underlying,
        "by_coin": by_coin,
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    o = a["overall"]
    lines = [f"SLIP overall n={o['n']} excluded={a['trades_excluded_no_next_bar']} "
             f"mean={o['mean_bp']}bp median={o['median_bp']}bp "
             f"p90={o['p90_bp']}bp p99={o['p99_bp']}bp "
             f"gt3bp={o['share_gt_3bp']} gt9bp={o['share_gt_9bp']}"]
    for label, s in sorted(a["by_underlying"].items()):
        lines.append(f"SLIP {label}: n={s['n']} mean={s['mean_bp']}bp "
                     f"median={s['median_bp']}bp p90={s['p90_bp']}bp")
    for label, s in sorted(a["by_coin"].items()):
        lines.append(f"SLIP {label}: n={s['n']} mean={s['mean_bp']}bp "
                     f"median={s['median_bp']}bp p90={s['p90_bp']}bp")
    return lines
