"""Concurrency / capital-occupancy anatomy of the pooled winners
(batch 66).

Each closed trade is the half-open interval [entry_t, exit_t).
Exact time-weighted concurrency and gross entry-notional
(entry_px x qty, not MTM) exposure via event sweep over the
window; overlap decomposed by coin pair and underlying pair;
entry-context PnL by positions already open at entry.
Gate pre-registered in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

from strategies.winner_coin_split.coin_split import trade_metrics
from strategies.winner_position_overlap import risk as R

__all__ = ["analyze", "summary_lines", "sweep_segments"]


def sweep_segments(trades: pd.DataFrame, start_ms: int, end_ms: int):
    """(durations_ms, concurrency, gross_notional) per constant segment."""
    events = []  # (t, d_count, d_notional)
    for _, tr in trades.iterrows():
        lo = max(int(tr["entry_t"]), start_ms)
        hi = min(int(tr["exit_t"]), end_ms)
        if hi <= lo:
            continue
        notional = float(tr["entry_px"]) * float(tr["qty"])
        events.append((lo, 1, notional))
        events.append((hi, -1, -notional))
    events.sort(key=lambda e: e[0])
    durs, concs, notionals = [], [], []
    count, notional, prev = 0, 0.0, start_ms
    i = 0
    while i < len(events):
        t = events[i][0]
        if t > prev:
            durs.append(t - prev)
            concs.append(count)
            notionals.append(notional)
        while i < len(events) and events[i][0] == t:
            count += events[i][1]
            notional += events[i][2]
            i += 1
        prev = t
    if end_ms > prev:
        durs.append(end_ms - prev)
        concs.append(count)
        notionals.append(notional)
    return (np.asarray(durs, float), np.asarray(concs, int),
            np.asarray(notionals, float))


def _weighted_pct(values, weights, pct):
    order = np.argsort(values)
    v, w = values[order], weights[order]
    cw = np.cumsum(w)
    return float(v[min(int(np.searchsorted(cw, pct / 100.0 * cw[-1])),
                       len(v) - 1)])


def _pair_overlap(trades: pd.DataFrame, key: str) -> dict:
    """Overlapping trade pairs + summed pairwise overlap hours,
    grouped by sorted pair of `key` values."""
    entry = trades["entry_t"].to_numpy(np.int64)
    exit_ = trades["exit_t"].to_numpy(np.int64)
    vals = trades[key].to_numpy()
    out = {}
    for i, j in itertools.combinations(range(len(trades)), 2):
        lo, hi = max(entry[i], entry[j]), min(exit_[i], exit_[j])
        if hi <= lo:
            continue
        pair = "|".join(sorted((str(vals[i]), str(vals[j]))))
        slot = out.setdefault(pair, {"pairs": 0, "overlap_hours": 0.0})
        slot["pairs"] += 1
        slot["overlap_hours"] += (hi - lo) / 3_600_000.0
    return dict(sorted(out.items()))


def _entry_context(trades: pd.DataFrame, inclusive: bool) -> dict:
    """PnL bucketed by other positions open at each trade's entry.

    Primary (inclusive=False): already open = entry_t < t < exit_t,
    so simultaneous dow entries don't count each other. Inclusive
    sensitivity also counts same-timestamp entries.
    """
    entry = trades["entry_t"].to_numpy(np.int64)
    exit_ = trades["exit_t"].to_numpy(np.int64)
    buckets = {}
    for i in range(len(trades)):
        if inclusive:
            n_open = int(((entry <= entry[i]) & (exit_ > entry[i])).sum()) - 1
        else:
            n_open = int(((entry < entry[i]) & (exit_ > entry[i])).sum())
        buckets.setdefault(min(n_open, 3), []).append(i)
    labels = {0: "entered_flat", 1: "entered_1_open",
              2: "entered_2_open", 3: "entered_3plus_open"}
    return {labels[k]: trade_metrics(trades.iloc[idx])
            for k, idx in sorted(buckets.items())}


def analyze(trades: pd.DataFrame, start_ms: int = R.START_MS,
            end_ms: int = R.END_MS) -> dict:
    if len(trades) == 0:
        return {"gate": {"passes": False, "reason": "no trades"}}
    durs, concs, notionals = sweep_segments(trades, start_ms, end_ms)
    total_ms = float(end_ms - start_ms)
    share = {int(k): float(durs[concs == k].sum() / total_ms)
             for k in sorted(set(concs.tolist()))}
    flat = share.get(0, 0.0)
    max_conc = int(concs.max()) if len(concs) else 0
    exposure = {
        "time_weighted_mean_usd": float((durs * notionals).sum() / total_ms),
        "time_weighted_median_usd": _weighted_pct(notionals, durs, 50),
        "time_weighted_p95_usd": _weighted_pct(notionals, durs, 95),
        "max_usd": float(notionals.max()) if len(notionals) else 0.0,
        "mean_when_invested_usd": float(
            (durs[concs > 0] * notionals[concs > 0]).sum()
            / durs[concs > 0].sum()) if (concs > 0).any() else 0.0,
    }
    for thr in R.EXPOSURE_THRESHOLDS_USD:
        exposure[f"share_time_above_{int(thr)}usd"] = float(
            durs[notionals > thr].sum() / total_ms)
    gate = {
        "max_concurrency": max_conc,
        "max_allowed_concurrency": R.GATE_MAX_CONCURRENCY,
        "flat_time_share": flat,
        "min_flat_share": R.GATE_MIN_FLAT_SHARE,
        "passes": bool(max_conc <= R.GATE_MAX_CONCURRENCY
                       and flat >= R.GATE_MIN_FLAT_SHARE),
    }
    return {
        "pooled": trade_metrics(trades),
        "window_hours": total_ms / 3_600_000.0,
        "max_concurrency": max_conc,
        "mean_concurrency_time_weighted": float(
            (durs * concs).sum() / total_ms),
        "time_share_by_concurrency": {str(k): v for k, v in share.items()},
        "time_share_flat": flat,
        "time_share_1": share.get(1, 0.0),
        "time_share_2": share.get(2, 0.0),
        "time_share_3plus": float(sum(v for k, v in share.items() if k >= 3)),
        "gross_notional_exposure": exposure,
        "base_equity_usd": R.BASE_EQUITY_USD,
        "overlap_by_coin_pair": _pair_overlap(trades, "coin"),
        "overlap_by_underlying_pair": _pair_overlap(trades, "underlying"),
        "entry_context_already_open": _entry_context(trades, False),
        "entry_context_inclusive_same_t": _entry_context(trades, True),
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    e = a["gross_notional_exposure"]
    lines = [
        f"maxConcurrency={a['max_concurrency']} "
        f"meanConc={a['mean_concurrency_time_weighted']:.3f} "
        f"flat={100 * a['time_share_flat']:.1f}% "
        f"1={100 * a['time_share_1']:.1f}% 2={100 * a['time_share_2']:.1f}% "
        f"3+={100 * a['time_share_3plus']:.1f}%",
        f"exposure mean=${e['time_weighted_mean_usd']:.0f} "
        f"median=${e['time_weighted_median_usd']:.0f} "
        f"p95=${e['time_weighted_p95_usd']:.0f} max=${e['max_usd']:.0f} "
        f"meanInvested=${e['mean_when_invested_usd']:.0f}",
    ]
    for label, m in a["entry_context_already_open"].items():
        lines.append(f"CTX {label}: trades={m['trades']} "
                     f"net=${m['net_pnl_usd']:.2f} "
                     f"exp=${m['expectancy_usd']:.2f} PF={m['profit_factor']:.2f}")
    return lines
