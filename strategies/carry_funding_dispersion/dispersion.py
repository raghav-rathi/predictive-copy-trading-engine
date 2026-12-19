"""Cross-coin hourly funding dispersion (batch 70).

If one coin persistently pays much richer funding than the
others, rotating the always-on short-perp carry into the
richest coin beats holding the equal-weight basket. This unit
measures the dispersion and the rotation gain UPPER BOUND
(always in the ex-post best coin, before any rotation costs,
slippage, or spot-leg churn) plus whether dispersion persists
(lag-24h autocorrelation of the spread) enough that a causal
rotation could capture any of it. Gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_dispersion import risk as R
from strategies.carry_funding_dispersion.funding_loader import load_aligned

__all__ = ["analyze_matrix", "lag_autocorr", "run_audit", "summary_lines"]


def _apr(rate):
    return float(rate * R.HOURS_PER_YEAR * 100.0)


def lag_autocorr(t_ms, x, lag_hours=24):
    """Pearson autocorr at a time lag; only exact-lag pairs count."""
    t = np.asarray(t_ms, dtype=np.int64)
    x = np.asarray(x, dtype=float)
    lag_ms = lag_hours * R.HOUR_MS
    pos = {int(v): i for i, v in enumerate(t)}
    a, b = [], []
    for i, v in enumerate(t):
        j = pos.get(int(v) + lag_ms)
        if j is not None:
            a.append(x[i])
            b.append(x[j])
    if len(a) < 3:
        return 0.0
    a, b = np.asarray(a), np.asarray(b)
    if a.std() == 0.0 or b.std() == 0.0:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def analyze_matrix(coins, t_ms, rates):
    """Dispersion stats for rates[n_hours, n_coins] (hourly funding)."""
    m = np.asarray(rates, dtype=float)
    t = np.asarray(t_ms, dtype=np.int64)
    spread = m.max(axis=1) - m.min(axis=1)
    best = m.argmax(axis=1)
    basket_apr = _apr(m.mean())
    best_apr = _apr(m.max(axis=1).mean())
    gain_pp = best_apr - basket_apr
    return {
        "hours": int(len(t)),
        "coins": list(coins),
        "per_coin_apr_pct": {c: _apr(m[:, i].mean())
                             for i, c in enumerate(coins)},
        "spread_bp_per_hr": {
            "mean": float(spread.mean() * 1e4),
            "median": float(np.median(spread) * 1e4),
            "p90": float(np.percentile(spread, 90) * 1e4),
            "max": float(spread.max() * 1e4),
        },
        "spread_apr_pp": {
            "mean": _apr(spread.mean()),
            "median": _apr(np.median(spread)),
            "p90": _apr(np.percentile(spread, 90)),
            "max": _apr(spread.max()),
        },
        "best_coin_share": {c: float((best == i).mean())
                            for i, c in enumerate(coins)},
        "equal_weight_basket_apr_pct": basket_apr,
        "always_best_coin_apr_pct": best_apr,
        # UPPER BOUND: ex-post best coin every hour, zero rotation
        # costs / slippage / spot churn. Not achievable causally.
        "rotation_gain_upper_bound_pp": gain_pp,
        "rotation_gain_upper_bound_usd_per_10k_yr":
            gain_pp / 100.0 * R.NOTIONAL_USD,
        "spread_lag24_autocorr": lag_autocorr(t, spread, 24),
        "spread_lag1_autocorr": lag_autocorr(t, spread, 1),
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    a = analyze_matrix(R.COINS, t, rates)
    gate = {"rotation_gain_upper_bound_pp":
                a["rotation_gain_upper_bound_pp"],
            "min_rotation_gain_pp": R.GATE_MIN_ROTATION_GAIN_PP,
            "spread_lag24_autocorr": a["spread_lag24_autocorr"],
            "min_spread_lag24_autocorr":
                R.GATE_MIN_SPREAD_LAG24_AUTOCORR,
            "passes": bool(a["rotation_gain_upper_bound_pp"]
                           >= R.GATE_MIN_ROTATION_GAIN_PP
                           and a["spread_lag24_autocorr"]
                           >= R.GATE_MIN_SPREAD_LAG24_AUTOCORR)}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "dispersion": a, "gate": gate,
            "verdict": "PASS" if gate["passes"] else "FAIL"}


def summary_lines(res):
    a = res["dispersion"]
    s, sa = a["spread_bp_per_hr"], a["spread_apr_pp"]
    lines = [f"DISPERSION hours={a['hours']} spread bp/hr "
             f"mean={s['mean']:.3f} median={s['median']:.3f} "
             f"p90={s['p90']:.3f} max={s['max']:.3f}",
             f"DISPERSION spread APR pp mean={sa['mean']:.2f} "
             f"median={sa['median']:.2f} p90={sa['p90']:.2f} "
             f"max={sa['max']:.2f}"]
    for c in a["coins"]:
        lines.append(f"DISPERSION {c}: apr={a['per_coin_apr_pct'][c]:.2f}% "
                     f"bestShare={100 * a['best_coin_share'][c]:.1f}%")
    lines.append(
        f"ROTATION upperBound: alwaysBestAPR="
        f"{a['always_best_coin_apr_pct']:.2f}% basketAPR="
        f"{a['equal_weight_basket_apr_pct']:.2f}% gain="
        f"{a['rotation_gain_upper_bound_pp']:.2f}pp "
        f"(${a['rotation_gain_upper_bound_usd_per_10k_yr']:.0f}/yr per $10k, "
        f"before rotation costs) spreadLag24Autocorr="
        f"{a['spread_lag24_autocorr']:.3f} lag1="
        f"{a['spread_lag1_autocorr']:.3f}")
    return lines
