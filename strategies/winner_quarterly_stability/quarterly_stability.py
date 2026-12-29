"""Quarterly stability of the pooled dow+hammer book (batch 80).

Pooled closed trades bucketed by calendar quarter of exit time
(UTC). Per quarter: trades, win%, net/gross/fees, PF, expectancy.
Quarters clipped by the backtest window are flagged partial
(2026Q1 is a ~2.5-week stub from 2026-03-14; 2026Q4 ends
2026-12-29). PF is None (JSON-safe) when a bucket has no losing
trades. Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_quarterly_stability import risk as R

__all__ = ["quarter_label", "bucket_stats", "analyze",
           "summary_lines"]


def quarter_label(ts: pd.Timestamp) -> str:
    return f"{ts.year}Q{(ts.month - 1) // 3 + 1}"


def _is_partial(label: str) -> bool:
    year, q = int(label[:4]), int(label[-1])
    q_start = pd.Timestamp(year=year, month=3 * (q - 1) + 1, day=1,
                           tz="UTC")
    q_end = q_start + pd.offsets.QuarterEnd(0) + pd.Timedelta(days=1)
    win_start = pd.to_datetime(R.START_MS, unit="ms", utc=True)
    win_end = pd.to_datetime(R.END_MS, unit="ms", utc=True)
    return bool(q_start < win_start or q_end > win_end)


def bucket_stats(net) -> dict:
    x = np.asarray(net, dtype=float)
    n = int(len(x))
    wins = float(x[x > 0].sum()) if n else 0.0
    losses = float(x[x < 0].sum()) if n else 0.0
    return {
        "trades": n,
        "win_rate": float((x > 0).mean()) if n else 0.0,
        "net_pnl_usd": float(x.sum()) if n else 0.0,
        "profit_factor": (wins / abs(losses)) if losses < 0 else None,
        "expectancy_usd": float(x.mean()) if n else 0.0,
    }


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    quarters = {}
    if n:
        ts = pd.to_datetime(trades["exit_t"].to_numpy(np.int64),
                            unit="ms", utc=True)
        labels = np.array([quarter_label(t) for t in ts])
        for lab in sorted(set(labels)):
            mask = labels == lab
            stats = bucket_stats(x[mask])
            stats["gross_pnl_usd"] = float(
                trades["gross_pnl"].to_numpy(float)[mask].sum())
            stats["fees_usd"] = float(
                trades["fees_usd"].to_numpy(float)[mask].sum())
            stats["partial"] = _is_partial(lab)
            quarters[lab] = stats
    qualifying = {k: v for k, v in quarters.items()
                  if v["trades"] >= R.GATE_MIN_TRADES_PER_QUARTER}
    failing = sorted(k for k, v in qualifying.items()
                     if v["expectancy_usd"] <= 0)
    passes = bool(qualifying and not failing)
    gate = {"min_trades_per_quarter": R.GATE_MIN_TRADES_PER_QUARTER,
            "qualifying_quarters": sorted(qualifying),
            "failing_quarters": failing,
            "passes": passes}
    if not qualifying:
        gate["reason"] = "no quarter with >=20 trades"
    return {
        "trades": n,
        "net_pnl_usd": float(x.sum()) if n else 0.0,
        "expectancy_usd": float(x.mean()) if n else 0.0,
        "win_rate": float((x > 0).mean()) if n else 0.0,
        "quarters": quarters,
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    def pf(v):
        return "inf" if v is None else f"{v:.2f}"
    lines = [f"QUARTERLY pooled n={a['trades']} "
             f"net=${a['net_pnl_usd']:.2f}"]
    for lab, s in a["quarters"].items():
        lines.append(
            f"  {lab}{' (partial)' if s['partial'] else ''}: "
            f"trades={s['trades']} win%={100 * s['win_rate']:.1f} "
            f"net=${s['net_pnl_usd']:.2f} PF={pf(s['profit_factor'])} "
            f"expectancy=${s['expectancy_usd']:.2f}")
    lines.append(f"  gate qualifying={a['gate']['qualifying_quarters']} "
                 f"failing={a['gate']['failing_quarters']} "
                 f"passes={a['gate']['passes']}")
    return lines
