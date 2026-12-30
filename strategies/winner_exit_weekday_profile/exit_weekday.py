"""Pooled PnL by UTC weekday of exit time (batch 81).

Entry weekday is the dow strategy's own design and exit hour was
audited in batch 78 (00Z = 114% of net); exit weekday is the
remaining calendar axis. Diagnostic only. Paper only."""
from __future__ import annotations
import numpy as np
import pandas as pd
from strategies.winner_exit_weekday_profile import risk as R
__all__ = ["WEEKDAYS", "analyze", "summary_lines"]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    days = {}
    if n:
        wd = pd.to_datetime(trades["exit_t"].to_numpy(np.int64),
                            unit="ms", utc=True).dayofweek.to_numpy()
        for d, name in enumerate(WEEKDAYS):
            m = wd == d
            v = x[m]
            wins = float(v[v > 0].sum()) if len(v) else 0.0
            losses = float(v[v < 0].sum()) if len(v) else 0.0
            days[name] = {"trades": int(m.sum()),
                          "win_rate": float((v > 0).mean()) if len(v) else 0.0,
                          "net_pnl_usd": float(v.sum()) if len(v) else 0.0,
                          "expectancy_usd": float(v.mean()) if len(v) else 0.0,
                          "profit_factor": (wins / abs(losses)) if losses < 0 else None,
                          "gross_pnl_usd": float(trades["gross_pnl"].to_numpy(float)[m].sum()),
                          "fees_usd": float(trades["fees_usd"].to_numpy(float)[m].sum())}
    net = float(x.sum()) if n else 0.0
    gated = {k: v for k, v in days.items() if v["trades"] >= R.GATE_MIN_TRADES}
    max_share = (max((v["net_pnl_usd"] for v in gated.values()), default=0.0) / net
                 if net > 0 else float("inf"))
    positive = sorted(k for k, v in gated.items() if v["net_pnl_usd"] > 0)
    passes = bool(gated and max_share <= R.GATE_MAX_WEEKDAY_SHARE
                  and len(positive) >= R.GATE_MIN_POSITIVE_WEEKDAYS)
    return {"trades": n, "net_pnl_usd": net,
            "expectancy_usd": float(x.mean()) if n else 0.0,
            "win_rate": float((x > 0).mean()) if n else 0.0,
            "weekdays": days,
            "gate": {"max_weekday_share": max_share,
                     "positive_weekdays": positive, "passes": passes}}

def summary_lines(a: dict) -> list:
    lines = [f"EXIT-WEEKDAY pooled n={a['trades']} net=${a['net_pnl_usd']:.2f}"]
    for name in WEEKDAYS:
        s = a["weekdays"].get(name)
        if s:
            share = (100 * s["net_pnl_usd"] / a["net_pnl_usd"]
                     if a["net_pnl_usd"] else 0.0)
            lines.append(f"EXIT-WEEKDAY {name} n={s['trades']} "
                         f"net=${s['net_pnl_usd']:.2f} share={share:.1f}% "
                         f"exp=${s['expectancy_usd']:.2f}")
    return lines
