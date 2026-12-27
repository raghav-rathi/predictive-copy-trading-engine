"""Exit-hour PnL profile (batch 78).

Pooled net PnL by UTC hour of exit_t (0-23): trades, net,
expectancy, win rate per hour; max hour share of pooled net;
count of positive hours. Entry-hour profile as sensitivity
(batch 65 found 00Z entry = 79.3% of net).
Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_exit_hour_profile import risk as R

__all__ = ["analyze", "summary_lines", "hour_profile"]

HOUR_MS = 3_600_000


def hour_profile(trades: pd.DataFrame, col: str) -> dict:
    n = int(len(trades))
    pnl = trades["net_pnl"].to_numpy(float) if n else np.array([])
    hours = ((trades[col].to_numpy(np.int64) // HOUR_MS) % 24
             if n else np.array([], dtype=int))
    pooled_net = float(pnl.sum()) if n else 0.0
    per_hour = {}
    for h in range(24):
        x = pnl[hours == h]
        per_hour[str(h)] = {
            "trades": int(len(x)),
            "net_usd": float(x.sum()) if len(x) else 0.0,
            "expectancy_usd": float(x.mean()) if len(x) else None,
            "win_rate": float((x > 0).mean()) if len(x) else None,
            "share_of_pooled_net": (
                float(x.sum() / pooled_net)
                if len(x) and pooled_net != 0 else None)}
    nets = np.array([per_hour[str(h)]["net_usd"] for h in range(24)])
    max_h = int(np.argmax(nets))
    min_h = int(np.argmin(nets))
    return {
        "column": col, "trades": n, "pooled_net_usd": pooled_net,
        "per_hour": per_hour,
        "max_hour": max_h, "max_hour_net_usd": float(nets[max_h]),
        "max_hour_share_of_pooled_net": (
            float(nets[max_h] / pooled_net) if pooled_net != 0
            else None),
        "min_hour": min_h, "min_hour_net_usd": float(nets[min_h]),
        "positive_hours": int((nets > 0).sum()),
        "negative_hours": int((nets < 0).sum()),
        "empty_hours": int(sum(1 for h in range(24)
                               if per_hour[str(h)]["trades"] == 0)),
    }


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    exit_p = hour_profile(trades, "exit_t")
    entry_p = hour_profile(trades, "entry_t")
    share = exit_p["max_hour_share_of_pooled_net"]
    passes = bool(n >= R.GATE_MIN_TRADES and share is not None
                  and share <= R.GATE_MAX_HOUR_SHARE
                  and exit_p["positive_hours"]
                  >= R.GATE_MIN_POSITIVE_HOURS)
    out = {"trades": n, "exit_hour": exit_p,
           "entry_hour_sensitivity": entry_p,
           "gate": {"max_hour_share_of_pooled_net": share,
                    "max_share_allowed": R.GATE_MAX_HOUR_SHARE,
                    "positive_hours": exit_p["positive_hours"],
                    "min_positive_hours": R.GATE_MIN_POSITIVE_HOURS,
                    "min_trades": R.GATE_MIN_TRADES,
                    "passes": passes}}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    elif share is None:
        out["gate"]["reason"] = "zero pooled net"
    return out


def _line(label: str, p: dict) -> str:
    share = p["max_hour_share_of_pooled_net"]
    return (f"{label}: max hour {p['max_hour']:02d}Z "
            f"net=${p['max_hour_net_usd']:.2f} "
            f"share={None if share is None else round(100 * share, 1)}% "
            f"positive_hours={p['positive_hours']}/24 "
            f"negative={p['negative_hours']} empty={p['empty_hours']} "
            f"min hour {p['min_hour']:02d}Z "
            f"net=${p['min_hour_net_usd']:.2f}")


def summary_lines(a: dict) -> list:
    lines = [f"EXIT_HOUR_PROFILE pooled_net="
             f"${a['exit_hour']['pooled_net_usd']:.2f} "
             f"trades={a['trades']}",
             "  " + _line("exit", a["exit_hour"]),
             "  " + _line("entry(sens)",
                          a["entry_hour_sensitivity"])]
    top = sorted(a["exit_hour"]["per_hour"].items(),
                 key=lambda kv: -kv[1]["net_usd"])[:5]
    lines.append("  top exit hours: " + ", ".join(
        f"{int(h):02d}Z ${v['net_usd']:.0f} (n={v['trades']})"
        for h, v in top))
    return lines
