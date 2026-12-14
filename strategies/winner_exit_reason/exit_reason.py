"""Exit-reason decomposition of the pooled winners (batch 65).

Partitions the same closed trades by realized exit_reason.
Gate pre-registered in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import pandas as pd

from strategies.winner_coin_split.coin_split import trade_metrics
from strategies.winner_exit_reason import risk as R

__all__ = ["analyze", "summary_lines"]


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades) == 0 or "exit_reason" not in trades.columns:
        return {"reasons": {}, "gate": {"passes": False, "reason": "no trades"}}
    tr = trades.copy()
    reasons = {str(reason): trade_metrics(sub)
               for reason, sub in tr.groupby("exit_reason")}
    cells = {}
    for slug in R.UNDERLYINGS:
        for reason, sub in tr[tr["underlying"] == slug].groupby("exit_reason"):
            cells[f"{slug}|{reason}"] = trade_metrics(sub)
    pooled_net = float(tr["net_pnl"].sum())
    shares = {k: (m["net_pnl_usd"] / pooled_net if pooled_net > 0 else 0.0)
              for k, m in reasons.items()}
    positive = [k for k, m in reasons.items()
                if m["trades"] >= R.MIN_REASON_TRADES and m["net_pnl_usd"] > 0]
    max_share = max(shares.values()) if shares else 1.0
    gate = {
        "net_shares": shares,
        "max_reason_net_share": float(max_share),
        "max_allowed_share": R.GATE_MAX_REASON_NET_SHARE,
        "positive_reasons_20plus": positive,
        "min_positive_reasons": R.GATE_MIN_POSITIVE_REASONS,
        "passes": bool(max_share <= R.GATE_MAX_REASON_NET_SHARE
                       and len(positive) >= R.GATE_MIN_POSITIVE_REASONS),
    }
    return {"pooled": trade_metrics(tr), "reasons": reasons,
            "per_slug_reason": cells, "gate": gate}


def summary_lines(a: dict) -> list:
    lines = []
    for reason, m in sorted(a["reasons"].items()):
        lines.append(f"REASON {reason}: trades={m['trades']} "
                     f"net=${m['net_pnl_usd']:.2f} PF={m['profit_factor']:.2f} "
                     f"exp=${m['expectancy_usd']:.2f} "
                     f"share={a['gate']['net_shares'][reason]:.1%}")
    return lines
