"""Funding-volatility regime vs forward carry (batch 76).

Causal daily sampling: every 24h, trailing-7d (168h) sample std
of the basket-mean hourly funding rate (feature, strictly
trailing) vs forward-7d basket funding APR. Samples split into
trailing-std quintiles; the gate is the Q5-Q1 forward-APR
spread. Funding-income diagnostic only; spot leg/drag not
modelled. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_volatility_regime import risk as R
from strategies.carry_funding_volatility_regime.funding_loader import load_aligned

__all__ = ["apr_pct", "daily_samples", "quintile_stats",
           "run_audit", "summary_lines"]


def apr_pct(mean_hourly_rate):
    """Annualise a mean hourly funding rate to APR percent."""
    return float(mean_hourly_rate) * R.HOURS_PER_YEAR * 100.0


def daily_samples(t_ms, basket_rate, roll=R.ROLL_HOURS,
                  forward=R.FORWARD_HOURS, step=R.SAMPLE_STEP_HOURS):
    """Causal daily samples from the basket hourly rate series.

    Returns dict of arrays: index, trailing_std (ddof=1 over
    [i-roll, i)), trailing_apr_pct, forward_apr_pct (over
    [i, i+forward)). Samples whose windows are not contiguous
    hourly timestamps are skipped.
    """
    t = np.asarray(t_ms, dtype=np.int64)
    x = np.asarray(basket_rate, dtype=float)
    idx, std, trail_apr, fwd_apr = [], [], [], []
    for i in range(roll, len(x) - forward + 1, step):
        if t[i] - t[i - roll] != roll * R.HOUR_MS:
            continue
        if t[i + forward - 1] - t[i] != (forward - 1) * R.HOUR_MS:
            continue
        trail = x[i - roll:i]
        idx.append(i)
        std.append(float(trail.std(ddof=1)))
        trail_apr.append(apr_pct(trail.mean()))
        fwd_apr.append(apr_pct(x[i:i + forward].mean()))
    return {"index": np.asarray(idx, dtype=int),
            "trailing_std": np.asarray(std, dtype=float),
            "trailing_apr_pct": np.asarray(trail_apr, dtype=float),
            "forward_apr_pct": np.asarray(fwd_apr, dtype=float)}


def quintile_stats(samples, n_groups=R.N_QUINTILES):
    """Forward APR by trailing-std quintile (equal-count groups)."""
    std = np.asarray(samples["trailing_std"], dtype=float)
    fwd = np.asarray(samples["forward_apr_pct"], dtype=float)
    trail = np.asarray(samples["trailing_apr_pct"], dtype=float)
    n = len(std)
    if n < n_groups:
        return {"observations": int(n), "quintiles": [],
                "q5_q1_spread_pp": None}
    order = np.argsort(std, kind="stable")
    groups = np.array_split(order, n_groups)
    quintiles = []
    for q, g in enumerate(groups, start=1):
        quintiles.append({
            "quintile": q,
            "n": int(len(g)),
            "trailing_std_min_bp": float(std[g].min() * 1e4),
            "trailing_std_max_bp": float(std[g].max() * 1e4),
            "trailing_std_mean_bp": float(std[g].mean() * 1e4),
            "trailing_apr_pct": float(trail[g].mean()),
            "forward_apr_pct": float(fwd[g].mean()),
            "forward_apr_median_pct": float(np.median(fwd[g])),
        })
    spread = quintiles[-1]["forward_apr_pct"] - quintiles[0]["forward_apr_pct"]
    return {"observations": int(n), "quintiles": quintiles,
            "q5_q1_spread_pp": float(spread)}


def _corr(a, b):
    if len(a) < 3 or np.std(a) == 0 or np.std(b) == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def _rankdata(a):
    order = np.argsort(a, kind="stable")
    ranks = np.empty(len(a), dtype=float)
    ranks[order] = np.arange(len(a), dtype=float)
    return ranks


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    basket_rate = rates.mean(axis=1)
    samples = daily_samples(t, basket_rate)
    stats = quintile_stats(samples)
    spread = stats["q5_q1_spread_pp"]
    passes = bool(spread is not None
                  and spread >= R.GATE_MIN_Q5_Q1_SPREAD_PP)
    gate = {"q5_q1_spread_pp": spread,
            "min_q5_q1_spread_pp": R.GATE_MIN_Q5_Q1_SPREAD_PP,
            "hours": int(len(t)), "passes": passes}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "hours": int(len(t)),
            "roll_hours": R.ROLL_HOURS,
            "forward_hours": R.FORWARD_HOURS,
            "sample_step_hours": R.SAMPLE_STEP_HOURS,
            "volatility_stats": stats,
            "corr_std_forward_apr": _corr(samples["trailing_std"],
                                          samples["forward_apr_pct"]),
            "spearman_std_forward_apr": _corr(
                _rankdata(samples["trailing_std"]),
                _rankdata(samples["forward_apr_pct"])),
            "basket_apr_pct": apr_pct(basket_rate.mean()),
            "basket_net_income_usd":
                float(basket_rate.sum() * R.NOTIONAL_USD * len(R.COINS)),
            "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    s = res["volatility_stats"]
    lines = []
    for q in s["quintiles"]:
        lines.append(
            f"Q{q['quintile']} n={q['n']} "
            f"trailStdMean={q['trailing_std_mean_bp']:.3f}bp/h "
            f"trailAPR={q['trailing_apr_pct']:.2f}% "
            f"fwdAPR={q['forward_apr_pct']:.2f}% "
            f"fwdAPRmed={q['forward_apr_median_pct']:.2f}%")
    spread = s["q5_q1_spread_pp"]
    lines.append(
        f"VOLREGIME obs={s['observations']} "
        f"Q5-Q1={'n/a' if spread is None else f'{spread:.2f}pp'} "
        f"corr={res['corr_std_forward_apr']:.3f} "
        f"spearman={res['spearman_std_forward_apr']:.3f} "
        f"basketAPR={res['basket_apr_pct']:.2f}%")
    return lines
