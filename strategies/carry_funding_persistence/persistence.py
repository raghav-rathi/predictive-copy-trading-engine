"""Funding-persistence trigger test (batch 65).

Non-overlapping trigger episodes per coin; forward 168h mean
funding vs unconditional baseline. Upper-bound (funding only).
Gate pre-registered in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.carry_deployment.deployment import FUNDING_DIR, load_funding
from strategies.carry_funding_persistence import risk as R

__all__ = ["analyze_coin", "analyze", "summary_lines", "episodes",
           "sign_runs", "autocorr"]


def _apr(mean_rate_per_hr: float) -> float:
    return float(mean_rate_per_hr * R.HOURS_PER_YEAR * 100.0)


def episodes(rates: np.ndarray, lookback=R.LOOKBACK_H,
             forward=R.FORWARD_H, trigger=R.TRIGGER_RATE_PER_HR) -> list:
    """Non-overlapping trigger episodes: (start_idx, fwd_mean_rate)."""
    out, i = [], lookback
    csum = np.concatenate([[0.0], np.cumsum(rates)])
    while i + forward <= len(rates):
        trailing = (csum[i] - csum[i - lookback]) / lookback
        if trailing > trigger:
            fwd = (csum[i + forward] - csum[i]) / forward
            out.append((int(i), float(fwd), float(trailing)))
            i += forward
        else:
            i += 1
    return out


def sign_runs(rates: np.ndarray) -> dict:
    if len(rates) == 0:
        return {"positive_runs": 0, "median_positive_run_h": 0.0,
                "max_positive_run_h": 0}
    pos = rates > 0
    runs, cur = [], 0
    for p in pos:
        if p:
            cur += 1
        elif cur:
            runs.append(cur)
            cur = 0
    if cur:
        runs.append(cur)
    return {"positive_runs": len(runs),
            "median_positive_run_h": float(np.median(runs)) if runs else 0.0,
            "max_positive_run_h": int(max(runs)) if runs else 0}


def autocorr(rates: np.ndarray, lag: int) -> float:
    if len(rates) <= lag or np.std(rates) == 0:
        return 0.0
    return float(np.corrcoef(rates[:-lag], rates[lag:])[0, 1])


def analyze_coin(t: np.ndarray, rates: np.ndarray) -> dict:
    eps = episodes(rates)
    fwd_aprs = [_apr(f) for _, f, _ in eps]
    return {
        "hours": int(len(rates)),
        "unconditional_apr_pct": _apr(float(rates.mean())) if len(rates) else 0.0,
        "episodes": len(eps),
        "conditional_fwd_apr_pct": float(np.mean(fwd_aprs)) if fwd_aprs else 0.0,
        "conditional_fwd_apr_median_pct": float(np.median(fwd_aprs)) if fwd_aprs else 0.0,
        "share_episodes_fwd_positive": float(np.mean([f > 0 for _, f, _ in eps]))
        if eps else 0.0,
        "sign_runs": sign_runs(rates),
        "autocorr_lag24": autocorr(rates, 24),
        "autocorr_lag168": autocorr(rates, 168),
        "_fwd_aprs": fwd_aprs,
    }


def analyze(funding_dir=FUNDING_DIR) -> dict:
    per_coin, all_fwd = {}, []
    for coin in R.COINS:
        t, r = load_funding(coin, funding_dir)
        m = (t >= R.WINDOW_START_MS) & (t < R.WINDOW_END_MS)
        res = analyze_coin(t[m], r[m])
        all_fwd.extend(res.pop("_fwd_aprs"))
        per_coin[coin] = res
    pooled_apr = float(np.mean(all_fwd)) if all_fwd else 0.0
    gate = {
        "pooled_conditional_apr_pct": pooled_apr,
        "min_conditional_apr_pct": R.GATE_MIN_CONDITIONAL_APR_PCT,
        "episodes": len(all_fwd),
        "min_episodes": R.GATE_MIN_EPISODES,
        "passes": bool(pooled_apr > R.GATE_MIN_CONDITIONAL_APR_PCT
                       and len(all_fwd) >= R.GATE_MIN_EPISODES),
    }
    return {"per_coin": per_coin, "pooled_episodes": len(all_fwd),
            "pooled_conditional_apr_pct": pooled_apr, "gate": gate}


def summary_lines(a: dict) -> list:
    lines = []
    for coin, r in a["per_coin"].items():
        lines.append(
            f"{coin}: uncond APR={r['unconditional_apr_pct']:.2f}% "
            f"episodes={r['episodes']} cond_fwd_APR={r['conditional_fwd_apr_pct']:.2f}% "
            f"median={r['conditional_fwd_apr_median_pct']:.2f}% "
            f"fwd_pos={r['share_episodes_fwd_positive']:.0%} "
            f"ac24={r['autocorr_lag24']:.2f} ac168={r['autocorr_lag168']:.2f} "
            f"med_pos_run={r['sign_runs']['median_positive_run_h']:.0f}h")
    lines.append(f"POOLED episodes={a['pooled_episodes']} "
                 f"cond_fwd_APR={a['pooled_conditional_apr_pct']:.2f}%")
    return lines
