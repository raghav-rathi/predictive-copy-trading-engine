"""Carry frontier / falsification scan (batch 61).

Question: over the full fixed window, is there ANY pre-registered
trailing-30d funding trigger threshold at which a delta-neutral
funding carry (short perp + long spot, $10k notional) clears
4.5% net APR on TOTAL capital with >= 30 deployed days?

This is a frontier/falsification scan, NOT parameter tuning to
pick a winner. The grid is fixed a priori:

    trailing-30d mean funding APR-equivalent > 5/10/15/20/25/30%
    x trailing-30d positive-hour share    > 50/65/80%

carry_v4 (batch 60) tested only the 25% / >80% cell: it never
fired in 90 days (max 30d mean 12.61% HYPE). This unit maps the
whole frontier over the full window so the ledger can see where
deployment actually starts and what it earns — including the
possibility that only a near-always-on low threshold clears,
which would be in-sample selection if adopted as a "trigger".

Mechanics (no lookahead):
  * Deployment for hour t is decided from the trailing 720 hourly
    funding rates STRICTLY BEFORE t (t-720h .. t-1h).
  * If deployed, the short perp collects funding_rate[t] *
    notional that hour (pays when the rate is negative).
  * Each contiguous deployment episode pays one honest round
    trip: 11bp of notional (spot maker 4.0bp + perp maker 1.5bp,
    each side; carry_v4's cost model). An episode still open at
    the window end is charged its closing leg too.
  * Net APR on deployed capital annualises net over deployed
    hours only. Net APR on total capital annualises net over the
    FULL window hours (idle/warmup capital counts against it) —
    that is the gate denominator.

NOT modelled (results are an UPPER BOUND): spot-leg basis risk
(perp/spot divergence), maker non-fill / queue risk, liquidation
or ADL on either leg, margin capital tied up on the perp leg
beyond the $10k notional denominator, exchange downtime.

Paper only. No network, no live orders.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1796911200000            # 2026-12-10T14:00:00Z (exclusive)
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
TRAILING_HOURS = 720                     # 30 days
NOTIONAL_USD = 10_000.0
ROUND_TRIP_BP = 11.0                     # honest maker-only RT (both legs)
THRESHOLDS_APR_PCT = (5.0, 10.0, 15.0, 20.0, 25.0, 30.0)
POSITIVITY = (0.50, 0.65, 0.80)
GATE_NET_APR_TOTAL_PCT = 4.5
GATE_MIN_DEPLOYED_DAYS = 30.0

REPO_ROOT = Path(__file__).resolve().parents[2]
FUNDING_DIR = REPO_ROOT / "data" / "funding"


def _iso(t_ms: int) -> str:
    return datetime.fromtimestamp(t_ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def trailing_stats(t_ms: np.ndarray, rates: np.ndarray,
                   window: int = TRAILING_HOURS):
    """Trailing mean / positive-share over the `window` hours
    strictly before each bar. NaN where history is incomplete or
    the trailing span is not exactly `window` contiguous hours
    (a cache gap must not silently stretch the window)."""
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    n = len(r)
    mean = np.full(n, np.nan)
    pos = np.full(n, np.nan)
    if n <= window:
        return mean, pos
    cs = np.concatenate([[0.0], np.cumsum(r)])
    cp = np.concatenate([[0.0], np.cumsum((r > 0).astype(float))])
    idx = np.arange(window, n)
    mean[idx] = (cs[idx] - cs[idx - window]) / window
    pos[idx] = (cp[idx] - cp[idx - window]) / window
    contiguous = (t[idx] - t[idx - window]) == window * HOUR_MS
    mean[idx[~contiguous]] = np.nan
    pos[idx[~contiguous]] = np.nan
    return mean, pos


def episodes(deployed: np.ndarray, t_ms: np.ndarray) -> list[tuple[int, int]]:
    """Contiguous deployed runs as (start_idx, end_idx_exclusive).
    A time gap > 1h breaks an episode even if both sides deploy."""
    dep = np.asarray(deployed, dtype=bool)
    t = np.asarray(t_ms, dtype=np.int64)
    out: list[tuple[int, int]] = []
    start = None
    for i in range(len(dep)):
        if dep[i] and start is None:
            start = i
        elif dep[i] and t[i] - t[i - 1] != HOUR_MS:
            out.append((start, i))
            start = i
        elif not dep[i] and start is not None:
            out.append((start, i))
            start = None
    if start is not None:
        out.append((start, len(dep)))
    return out


def evaluate_cell(t_ms, rates, mean_apr_pct, pos_share,
                  threshold_apr_pct: float, positivity: float,
                  window_start_ms: int = WINDOW_START_MS,
                  window_end_ms: int = WINDOW_END_MS,
                  notional: float = NOTIONAL_USD,
                  round_trip_bp: float = ROUND_TRIP_BP) -> dict:
    """One frontier cell for one coin."""
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    in_window = (t >= window_start_ms) & (t < window_end_ms)
    window_hours = (window_end_ms - window_start_ms) / HOUR_MS
    deployed = (in_window
                & (np.asarray(mean_apr_pct, dtype=float) > threshold_apr_pct)
                & (np.asarray(pos_share, dtype=float) > positivity))
    eps = episodes(deployed, t)
    gross = float(notional * r[deployed].sum()) if deployed.any() else 0.0
    cost_per_episode = notional * round_trip_bp / 10_000.0
    costs = float(cost_per_episode * len(eps))
    net = gross - costs
    dep_hours = int(deployed.sum())
    ep_rows = []
    for s, e in eps:
        ep_gross = float(notional * r[s:e].sum())
        ep_rows.append({
            "start": _iso(int(t[s])), "end_exclusive": _iso(int(t[e - 1] + HOUR_MS)),
            "hours": int(e - s), "gross_usd": ep_gross,
            "net_usd": ep_gross - cost_per_episode,
        })
    return {
        "threshold_apr_pct": float(threshold_apr_pct),
        "positivity": float(positivity),
        "deployed_hours": dep_hours,
        "deployed_days": dep_hours / 24.0,
        "episodes": len(eps),
        "gross_funding_usd": gross,
        "episode_costs_usd": costs,
        "net_usd": net,
        "net_apr_deployed_pct": (net / notional * HOURS_PER_YEAR / dep_hours * 100.0
                                 if dep_hours else 0.0),
        "net_apr_total_pct": net / notional * HOURS_PER_YEAR / window_hours * 100.0,
        "episode_detail": ep_rows,
        "gate_pass": bool(dep_hours / 24.0 >= GATE_MIN_DEPLOYED_DAYS
                          and net / notional * HOURS_PER_YEAR / window_hours * 100.0
                          > GATE_NET_APR_TOTAL_PCT),
    }


def scan_coin(coin: str, t_ms, rates,
              window_start_ms: int = WINDOW_START_MS,
              window_end_ms: int = WINDOW_END_MS) -> dict:
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    mean, pos = trailing_stats(t, r)
    mean_apr = mean * HOURS_PER_YEAR * 100.0
    in_window = (t >= window_start_ms) & (t < window_end_ms)
    eligible = in_window & np.isfinite(mean_apr) & np.isfinite(pos)
    cells = [evaluate_cell(t, r, mean_apr, pos, thr, p,
                           window_start_ms, window_end_ms)
             for thr in THRESHOLDS_APR_PCT for p in POSITIVITY]
    # Always-on benchmark over eligible hours (context, not a cell):
    # threshold -inf / positivity -inf deploys whenever stats exist.
    bench_dep = eligible
    bench_eps = episodes(bench_dep, t)
    bench_gross = float(NOTIONAL_USD * r[bench_dep].sum()) if bench_dep.any() else 0.0
    bench_net = bench_gross - NOTIONAL_USD * ROUND_TRIP_BP / 10_000.0 * len(bench_eps)
    window_hours = (window_end_ms - window_start_ms) / HOUR_MS
    return {
        "coin": coin,
        "window_hours": window_hours,
        "bars_in_window": int(in_window.sum()),
        "eligible_hours": int(eligible.sum()),
        "first_eligible": _iso(int(t[eligible][0])) if eligible.any() else None,
        "mean_funding_apr_pct_window": float(r[in_window].mean() * HOURS_PER_YEAR * 100.0),
        "positive_share_window": float((r[in_window] > 0).mean()),
        "max_trailing30d_mean_apr_pct": (float(np.nanmax(mean_apr[in_window]))
                                         if eligible.any() else None),
        "min_trailing30d_mean_apr_pct": (float(np.nanmin(mean_apr[in_window]))
                                         if eligible.any() else None),
        "always_on_benchmark": {
            "deployed_hours": int(bench_dep.sum()),
            "episodes": len(bench_eps),
            "gross_funding_usd": bench_gross,
            "net_usd": bench_net,
            "net_apr_total_pct": bench_net / NOTIONAL_USD * HOURS_PER_YEAR
                                 / window_hours * 100.0,
        },
        "cells": cells,
    }


def load_funding(coin: str, funding_dir: str | Path = FUNDING_DIR):
    path = Path(funding_dir) / f"{coin}_1h.csv"
    df = pd.read_csv(path)
    df = df.sort_values("t").drop_duplicates(subset="t", keep="last")
    return (df["t"].to_numpy(dtype=np.int64),
            df["funding_rate"].to_numpy(dtype=float))


def run_scan(funding_dir: str | Path = FUNDING_DIR) -> dict:
    per_coin = {}
    passing = []
    for coin in COINS:
        t, r = load_funding(coin, funding_dir)
        res = scan_coin(coin, t, r)
        per_coin[coin] = res
        for cell in res["cells"]:
            if cell["gate_pass"]:
                passing.append({"coin": coin,
                                "threshold_apr_pct": cell["threshold_apr_pct"],
                                "positivity": cell["positivity"],
                                "deployed_days": cell["deployed_days"],
                                "net_apr_total_pct": cell["net_apr_total_pct"],
                                "net_usd": cell["net_usd"]})
    return {
        "window": {"start_ms": WINDOW_START_MS, "end_ms_exclusive": WINDOW_END_MS,
                   "start": _iso(WINDOW_START_MS), "end_exclusive": _iso(WINDOW_END_MS),
                   "hours": (WINDOW_END_MS - WINDOW_START_MS) / HOUR_MS},
        "grid": {"thresholds_apr_pct": list(THRESHOLDS_APR_PCT),
                 "positivity": list(POSITIVITY),
                 "trailing_hours": TRAILING_HOURS,
                 "notional_usd": NOTIONAL_USD,
                 "round_trip_bp_per_episode": ROUND_TRIP_BP},
        "gate": {"net_apr_total_pct_gt": GATE_NET_APR_TOTAL_PCT,
                 "min_deployed_days": GATE_MIN_DEPLOYED_DAYS,
                 "pass": bool(passing), "passing_cells": passing},
        "per_coin": per_coin,
        "caveats": [
            "Frontier/falsification scan, not parameter tuning: a low "
            "threshold clearing in-sample is selection, not evidence "
            "the threshold was knowable ex ante.",
            "Spot-leg basis risk unmodelled: all APRs are upper bounds.",
            "Maker fill assumed at each episode open/close; non-fill "
            "is a missed deployment, not modelled.",
            "Denominator is $10k notional; perp margin capital beyond "
            "that would lower APR on total capital further.",
            "First ~29 window days are warmup (trailing 720h not yet "
            "available in cache) and count as idle in total-capital APR.",
        ],
    }
