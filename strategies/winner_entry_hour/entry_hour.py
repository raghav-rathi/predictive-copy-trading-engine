"""Entry-hour (UTC session block) anatomy, pooled winners (batch 65).

Partitions the same closed trades by entry hour. Gate
pre-registered in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_coin_split.coin_split import trade_metrics
from strategies.winner_entry_hour import risk as R

__all__ = ["analyze", "summary_lines", "entry_hours", "block_of"]


def entry_hours(trades: pd.DataFrame) -> np.ndarray:
    return ((trades["entry_t"].to_numpy(np.int64) // 3_600_000) % 24)


def block_of(hour: int) -> str:
    for lo, hi, label in R.BLOCKS:
        if lo <= hour < hi:
            return label
    raise ValueError(f"hour out of range: {hour}")


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades) == 0:
        return {"blocks": {}, "gate": {"passes": False, "reason": "no trades"}}
    tr = trades.copy()
    tr["entry_hour"] = entry_hours(tr)
    tr["block"] = [block_of(int(h)) for h in tr["entry_hour"]]
    blocks = {label: trade_metrics(tr[tr["block"] == label])
              for _, _, label in R.BLOCKS}
    per_hour = {}
    for h in range(24):
        sub = tr[tr["entry_hour"] == h]
        per_hour[str(h)] = {"trades": int(len(sub)),
                            "net_pnl_usd": float(sub["net_pnl"].sum())}
    pooled_net = float(tr["net_pnl"].sum())
    positive = [label for label, m in blocks.items()
                if m["trades"] >= R.MIN_BLOCK_TRADES and m["net_pnl_usd"] > 0]
    max_share = (max(m["net_pnl_usd"] for m in blocks.values()) / pooled_net
                 if pooled_net > 0 else float("inf"))
    gate = {
        "positive_blocks_30plus": positive,
        "min_positive_blocks": R.GATE_MIN_POSITIVE_BLOCKS,
        "max_block_net_share": float(max_share),
        "max_allowed_share": R.GATE_MAX_BLOCK_NET_SHARE,
        "passes": bool(len(positive) >= R.GATE_MIN_POSITIVE_BLOCKS
                       and max_share < R.GATE_MAX_BLOCK_NET_SHARE),
    }
    return {"pooled": trade_metrics(tr), "blocks": blocks,
            "per_hour": per_hour, "gate": gate}


def summary_lines(a: dict) -> list:
    lines = []
    for label, m in a["blocks"].items():
        lines.append(f"BLOCK {label}: trades={m['trades']} "
                     f"net=${m['net_pnl_usd']:.2f} PF={m['profit_factor']:.2f} "
                     f"exp=${m['expectancy_usd']:.2f}")
    best = max(a["per_hour"].items(), key=lambda kv: kv[1]["net_pnl_usd"])
    lines.append(f"best entry hour {best[0]}Z net=${best[1]['net_pnl_usd']:.2f} "
                 f"trades={best[1]['trades']}")
    return lines
