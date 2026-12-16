"""Funding-rate autocorrelation / sign persistence (batch 67).

Per coin, on the hourly funding_rate series bound to
[START_MS, END_MS): Pearson autocorrelation at lags
1/6/24/72/168h, 24h sign persistence
P(rate>0 at t+24 | rate>0 at t) (and the negative-side
analogue for context), unconditional positive share, and
mean funding APR (mean hourly rate * 8760). Pairs are formed
on the exact hourly grid: a pair counts only when both
timestamps are present exactly `lag` hours apart, so cache
gaps can never silently shorten a lag. This is a persistence
measurement, not a trade book: no entries, no costs, no PnL.
Gate pre-registered in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from strategies.carry_funding_autocorrelation import risk as R

REPO_ROOT = Path(__file__).resolve().parents[2]
FUNDING_DIR = REPO_ROOT / "data" / "funding"

__all__ = ["analyze", "summary_lines", "audit_series", "load_funding",
           "run_audit", "autocorrelation", "sign_persistence"]


def _iso(t_ms: int) -> str:
    return datetime.fromtimestamp(
        t_ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _grid(t_ms, rates, window_start_ms, window_end_ms):
    """Hourly grid over the window; NaN where a row is missing."""
    n = int(round((window_end_ms - window_start_ms) / R.HOUR_MS))
    grid = np.full(n, np.nan)
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    m = (t >= window_start_ms) & (t < window_end_ms)
    idx = ((t[m] - window_start_ms) // R.HOUR_MS).astype(int)
    on_grid = (t[m] - window_start_ms) % R.HOUR_MS == 0
    grid[idx[on_grid]] = r[m][on_grid]  # last duplicate wins
    return grid


def _pairs(grid, lag):
    a, b = grid[:-lag], grid[lag:]
    ok = np.isfinite(a) & np.isfinite(b)
    return a[ok], b[ok]


def autocorrelation(grid, lag: int):
    """Pearson corr(rate_t, rate_{t+lag}); None if degenerate."""
    a, b = _pairs(np.asarray(grid, dtype=float), lag)
    if len(a) < 3 or np.ptp(a) == 0 or np.ptp(b) == 0:
        return None, int(len(a))
    return float(np.corrcoef(a, b)[0, 1]), int(len(a))


def sign_persistence(grid, lag: int, positive: bool = True):
    """P(sign holds at t+lag | sign at t); None if no base cases."""
    a, b = _pairs(np.asarray(grid, dtype=float), lag)
    base = a > 0 if positive else a < 0
    if base.sum() == 0:
        return None, 0
    held = b[base] > 0 if positive else b[base] < 0
    return float(held.mean()), int(base.sum())


def audit_series(label: str, t_ms, rates,
                 window_start_ms: int = R.WINDOW_START_MS,
                 window_end_ms: int = R.WINDOW_END_MS) -> dict:
    grid = _grid(t_ms, rates, window_start_ms, window_end_ms)
    present = grid[np.isfinite(grid)]
    lags = {}
    for lag in R.LAGS_H:
        corr, pairs = autocorrelation(grid, lag)
        lags[f"lag_{lag}h"] = {"lag_h": lag, "autocorrelation": corr,
                               "pairs": pairs}
    pos_persist, pos_base = sign_persistence(grid, R.SIGN_LAG_H, True)
    neg_persist, neg_base = sign_persistence(grid, R.SIGN_LAG_H, False)
    mean_rate = float(present.mean()) if len(present) else 0.0
    return {
        "label": label,
        "hours_in_window": int(len(present)),
        "window_hours": int(len(grid)),
        "coverage_share": len(present) / len(grid) if len(grid) else 0.0,
        "mean_hourly_rate": mean_rate,
        "mean_funding_apr_pct": mean_rate * R.HOURS_PER_YEAR * 100.0,
        "median_hourly_rate": float(np.median(present)) if len(present) else 0.0,
        "positive_share": float((present > 0).mean()) if len(present) else 0.0,
        "negative_share": float((present < 0).mean()) if len(present) else 0.0,
        "autocorrelation": lags,
        "sign_persistence_24h": pos_persist,
        "sign_persistence_24h_base_cases": pos_base,
        "negative_sign_persistence_24h": neg_persist,
        "negative_sign_persistence_24h_base_cases": neg_base,
    }


def analyze(series: dict) -> dict:
    """series: {coin: (t_ms array, funding_rate array)}."""
    per_coin = {c: audit_series(c, *series[c]) for c in R.COINS}
    gate_lag = f"lag_{R.GATE_LAG_H}h"
    autocorr_ok = [c for c in R.COINS
                   if (per_coin[c]["autocorrelation"][gate_lag]
                       ["autocorrelation"] or -1.0) > R.GATE_MIN_AUTOCORR]
    persist_ok = [c for c in R.COINS
                  if (per_coin[c]["sign_persistence_24h"] or -1.0)
                  > R.GATE_MIN_SIGN_PERSISTENCE]
    gate = {
        "lag_h": R.GATE_LAG_H,
        "min_autocorrelation": R.GATE_MIN_AUTOCORR,
        "min_sign_persistence": R.GATE_MIN_SIGN_PERSISTENCE,
        "min_coins_each": R.GATE_MIN_COINS,
        "autocorrelation_by_coin": {
            c: per_coin[c]["autocorrelation"][gate_lag]["autocorrelation"]
            for c in R.COINS},
        "sign_persistence_by_coin": {
            c: per_coin[c]["sign_persistence_24h"] for c in R.COINS},
        "coins_passing_autocorrelation": autocorr_ok,
        "coins_passing_sign_persistence": persist_ok,
        "autocorrelation_ok": len(autocorr_ok) >= R.GATE_MIN_COINS,
        "sign_persistence_ok": len(persist_ok) >= R.GATE_MIN_COINS,
    }
    gate["passes"] = bool(gate["autocorrelation_ok"]
                          and gate["sign_persistence_ok"])
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms_exclusive": R.WINDOW_END_MS,
                   "start": _iso(R.WINDOW_START_MS),
                   "end_exclusive": _iso(R.WINDOW_END_MS),
                   "hours": (R.WINDOW_END_MS - R.WINDOW_START_MS) / R.HOUR_MS},
        "cost_model": {
            "detail": "measurement only -- no trades, no costs, no PnL; "
                      "mean funding APR is gross on notional before the "
                      "11bp maker round trip / spot drag of the carry "
                      "deployment units",
        },
        "books": per_coin,
        "per_coin": per_coin,
        "summary": {
            "mean_funding_apr_pct_by_coin": {
                c: per_coin[c]["mean_funding_apr_pct"] for c in R.COINS},
            "lag24_autocorrelation_by_coin":
                gate["autocorrelation_by_coin"],
            "sign_persistence_24h_by_coin":
                gate["sign_persistence_by_coin"],
        },
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
        "caveats": [
            "Persistence is not profitability: a persistent but tiny "
            "or negative-mean funding rate still loses after spot drag.",
            "Sign persistence is flattered by a high unconditional "
            "positive share; compare against positive_share, not 0.5.",
            "Autocorrelation is regime-dependent; one window, one "
            "regime -- not forward evidence.",
            "Overlapping lag pairs are not independent samples; no "
            "significance claim is made.",
        ],
    }


def load_funding(coin: str, funding_dir=FUNDING_DIR):
    df = pd.read_csv(Path(funding_dir) / f"{coin}_1h.csv")
    df = df.sort_values("t").drop_duplicates(subset="t", keep="last")
    return (df["t"].to_numpy(dtype=np.int64),
            df["funding_rate"].to_numpy(dtype=float))


def run_audit(funding_dir=FUNDING_DIR) -> dict:
    return analyze({c: load_funding(c, funding_dir) for c in R.COINS})


def summary_lines(a: dict) -> list:
    lines = []
    for c in R.COINS:
        m = a["per_coin"][c]
        ac = " ".join(
            f"lag{lag}={m['autocorrelation'][f'lag_{lag}h']['autocorrelation']:.3f}"
            for lag in R.LAGS_H)
        lines.append(
            f"{c}: hours={m['hours_in_window']} "
            f"meanAPR={m['mean_funding_apr_pct']:.2f}% "
            f"posShare={m['positive_share']:.3f} {ac} "
            f"signPersist24={m['sign_persistence_24h']:.3f} "
            f"(n={m['sign_persistence_24h_base_cases']}) "
            f"negPersist24={m['negative_sign_persistence_24h']:.3f}")
    return lines
