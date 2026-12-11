"""Temporal-stability core: subperiod splits + rolling net.

Batch 62 diagnostic on the registry winners' closed trades. A trade
belongs to the subperiod containing its exit_t (PnL realisation).
Halves/thirds are equal time slices of the window; months are UTC
calendar months; the rolling series is trailing-60-day net evaluated
at each UTC midnight plus the window end.

Gate (pre-registered in CALIBRATION.md): PASS only if BOTH halves are
net-positive for EACH underlying (haircut cost model). Paper only.
"""

import numpy as np
import pandas as pd

DAY_MS = 86_400_000


def _profit_factor(net: np.ndarray) -> float:
    gross_win = float(net[net > 0].sum())
    gross_loss = float(-net[net <= 0].sum())
    if gross_loss > 0:
        return gross_win / gross_loss
    return float("inf") if gross_win > 0 else 0.0


def summarize_trades(trades: pd.DataFrame) -> dict:
    """Headline stats for a (sub)set of closed trades.

    Expects columns net_pnl, gross_pnl, fees_usd. Empty-safe.
    """
    n = len(trades)
    if n == 0:
        return {"trades": 0, "win_rate": 0.0, "net_pnl_usd": 0.0,
                "gross_pnl_usd": 0.0, "total_fees_usd": 0.0,
                "profit_factor": 0.0, "expectancy_usd": 0.0}
    net = trades["net_pnl"].to_numpy(float)
    return {
        "trades": int(n),
        "win_rate": float((net > 0).mean()),
        "net_pnl_usd": float(net.sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "profit_factor": _profit_factor(net),
        "expectancy_usd": float(net.mean()),
    }


def slice_edges(start_ms: int, end_ms: int, n_slices: int) -> list:
    """Equal time-slice edges [start, ..., end] (integer ms)."""
    if n_slices < 1:
        raise ValueError(f"n_slices must be >= 1: {n_slices}")
    span = int(end_ms) - int(start_ms)
    return [int(start_ms) + span * i // n_slices for i in range(n_slices + 1)]


def split_by_edges(trades: pd.DataFrame, edges: list) -> list:
    """Summarize trades per [edges[i], edges[i+1]) slice, by exit_t.

    The final slice also includes trades exiting exactly at edges[-1]
    only if edges[-1] is past the window end -- in practice exit_t is
    always < window end, so the half-open convention loses nothing;
    trades outside [edges[0], edges[-1]) are excluded and counted in
    no slice (callers use window edges, so there are none).
    """
    out = []
    exit_t = trades["exit_t"].to_numpy() if len(trades) else np.array([], dtype=int)
    for i in range(len(edges) - 1):
        mask = (exit_t >= edges[i]) & (exit_t < edges[i + 1])
        row = summarize_trades(trades[mask])
        row.update({"slice": i + 1, "start_ms": int(edges[i]),
                    "end_ms": int(edges[i + 1])})
        out.append(row)
    return out


def month_edges(start_ms: int, end_ms: int) -> list:
    """(label, start_ms, end_ms) per UTC calendar month touching window."""
    start = pd.Timestamp(start_ms, unit="ms", tz="UTC")
    end = pd.Timestamp(end_ms, unit="ms", tz="UTC")
    months = pd.period_range(start, end - pd.Timedelta(milliseconds=1), freq="M")
    out = []
    for per in months:
        m_start = per.start_time.tz_localize("UTC")
        m_end = (per + 1).start_time.tz_localize("UTC")
        out.append((str(per), int(m_start.timestamp() * 1000),
                    int(m_end.timestamp() * 1000)))
    return out


def monthly(trades: pd.DataFrame, start_ms: int, end_ms: int) -> list:
    """Per-calendar-month summaries (by exit_t), all window months kept."""
    out = []
    exit_t = trades["exit_t"].to_numpy() if len(trades) else np.array([], dtype=int)
    for label, m_start, m_end in month_edges(start_ms, end_ms):
        mask = (exit_t >= m_start) & (exit_t < m_end)
        row = summarize_trades(trades[mask])
        row.update({"month": label, "start_ms": m_start, "end_ms": m_end})
        out.append(row)
    return out


def rolling_net(trades: pd.DataFrame, start_ms: int, end_ms: int,
                window_days: int = 60) -> dict:
    """Trailing ``window_days`` net PnL by exit_t.

    Evaluated at each UTC midnight in (start, end] plus the window end
    itself (so the final point covers every trade). A trade counts at
    evaluation time T iff T - window < exit_t <= T.
    """
    first_midnight = (int(start_ms) // DAY_MS + 1) * DAY_MS
    ends = list(range(first_midnight, int(end_ms) + 1, DAY_MS))
    if not ends or ends[-1] != int(end_ms):
        ends.append(int(end_ms))
    window_ms = int(window_days) * DAY_MS
    if len(trades):
        order = np.argsort(trades["exit_t"].to_numpy())
        exit_t = trades["exit_t"].to_numpy()[order]
        net = trades["net_pnl"].to_numpy(float)[order]
    else:
        exit_t = np.array([], dtype=int)
        net = np.array([], dtype=float)
    csum = np.concatenate([[0.0], np.cumsum(net)])
    series = []
    for t_end in ends:
        hi = int(np.searchsorted(exit_t, t_end, side="right"))
        lo = int(np.searchsorted(exit_t, t_end - window_ms, side="right"))
        series.append({"end_ms": int(t_end),
                       "end_iso": pd.Timestamp(t_end, unit="ms", tz="UTC").isoformat(),
                       "net_pnl_usd": float(csum[hi] - csum[lo]),
                       "trades": int(hi - lo)})
    values = np.array([s["net_pnl_usd"] for s in series])
    best = series[int(values.argmax())]
    worst = series[int(values.argmin())]
    return {
        "window_days": int(window_days),
        "series": series,
        "summary": {
            "points": len(series),
            "min_net_usd": float(values.min()),
            "min_end_iso": worst["end_iso"],
            "max_net_usd": float(values.max()),
            "max_end_iso": best["end_iso"],
            "median_net_usd": float(np.median(values)),
            "frac_positive": float((values > 0).mean()),
            "last_net_usd": float(values[-1]),
            "last_end_iso": series[-1]["end_iso"],
        },
    }


def evaluate_gate(halves_by_underlying: dict) -> dict:
    """Pre-registered gate: both halves net-positive for EACH underlying.

    ``halves_by_underlying``: {slug: [half1_row, half2_row]} as produced
    by split_by_edges. Combined is reported by the runner, not gated.
    """
    per = {}
    for slug, halves in halves_by_underlying.items():
        nets = [float(h["net_pnl_usd"]) for h in halves]
        per[slug] = {"half_nets_usd": nets,
                     "both_positive": bool(len(nets) == 2 and all(v > 0 for v in nets))}
    return {"per_underlying": per,
            "passes": bool(per and all(v["both_positive"] for v in per.values()))}
