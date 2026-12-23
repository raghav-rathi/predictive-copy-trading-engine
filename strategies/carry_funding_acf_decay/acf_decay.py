"""Funding-level autocorrelation decay for carry (batch 74).

Always-on delta-neutral carry (long spot / short perp) collects
hourly funding when positive, pays when negative. This unit
asks how persistent the funding LEVEL is: autocorrelation at
lags 1/6/12/24/48/72/168h per coin and for the equal-weight
basket, plus the half-life (first lag where ACF crosses 0.5,
linearly interpolated between sampled lags). A long half-life
means today's level informs deployment/sizing; fast decay
means take the average. Funding-income diagnostic only; spot
leg/drag not modelled. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_acf_decay import risk as R
from strategies.carry_funding_acf_decay.funding_loader import load_aligned

__all__ = ["acf", "acf_curve", "half_life", "analyze_series",
           "run_audit", "summary_lines"]


def acf(x, lag):
    """Lag-`lag` autocorrelation: Pearson corr of (x[:-lag], x[lag:]).

    Each segment is demeaned by its own mean (corrcoef). None
    if the series is too short or either segment is constant.
    """
    x = np.asarray(x, dtype=float)
    if lag < 1 or len(x) <= lag + 1:
        return None
    a, b = x[:-lag], x[lag:]
    if a.std() == 0.0 or b.std() == 0.0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def acf_curve(x, lags=R.LAGS_H):
    """{lag_h: acf} over the sampled lags."""
    return {int(lag): acf(x, int(lag)) for lag in lags}


def half_life(curve):
    """First lag (hours) where ACF crosses 0.5, interpolated.

    Linear interpolation between the sampled lags bracketing
    0.5, with lag 0 anchored at ACF 1.0. Returns None if ACF
    stays above 0.5 through the largest sampled lag (report
    as >168h) or the curve has undefined values.
    """
    pts = [(0.0, 1.0)] + sorted(
        (float(lag), v) for lag, v in curve.items() if v is not None)
    if len(pts) < 2:
        return None
    for (l0, a0), (l1, a1) in zip(pts, pts[1:]):
        if a1 <= 0.5:
            if a0 == a1:
                return float(l1)
            frac = (a0 - 0.5) / (a0 - a1)
            return float(l0 + frac * (l1 - l0))
    return None


def analyze_series(label, rates):
    """ACF curve, half-life and APR context for one rate series."""
    r = np.asarray(rates, dtype=float)
    curve = acf_curve(r)
    hl = half_life(curve)
    return {
        "label": label,
        "hours": int(len(r)),
        "apr_pct": float(r.mean() * R.HOURS_PER_YEAR * 100.0)
                   if len(r) else 0.0,
        "hourly_std": float(r.std(ddof=1)) if len(r) > 1 else 0.0,
        "acf": {str(lag): v for lag, v in curve.items()},
        "half_life_h": hl,
        "half_life_label": (f"{hl:.1f}h" if hl is not None
                            else f">{max(R.LAGS_H)}h"),
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    per_coin = {c: analyze_series(c, rates[:, i])
                for i, c in enumerate(R.COINS)}
    basket_rate = rates.mean(axis=1)
    basket = analyze_series("BASKET", basket_rate)
    lag24 = basket["acf"].get("24")
    hl = basket["half_life_h"]
    # Never crossing 0.5 within 168h means half-life > 168h,
    # which clears the >= 12h leg by construction.
    hl_ok = hl is None or hl >= R.GATE_MIN_BASKET_HALF_LIFE_H
    passes = bool(lag24 is not None
                  and lag24 >= R.GATE_MIN_BASKET_LAG24_ACF and hl_ok)
    gate = {"basket_lag24_acf": lag24,
            "basket_half_life_h": hl,
            "basket_half_life_label": basket["half_life_label"],
            "min_basket_lag24_acf": R.GATE_MIN_BASKET_LAG24_ACF,
            "min_basket_half_life_h": R.GATE_MIN_BASKET_HALF_LIFE_H,
            "hours": int(len(t)),
            "passes": passes}
    if lag24 is None:
        gate["reason"] = "undefined basket lag-24 ACF"
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "hours": int(len(t)),
            "lags_h": list(R.LAGS_H),
            "per_coin": per_coin,
            "basket": basket,
            "basket_apr_pct": basket["apr_pct"],
            "basket_net_income_usd":
                float(basket_rate.sum() * R.NOTIONAL_USD * len(R.COINS)),
            "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    lines = []
    for label, a in list(res["per_coin"].items()) + [("BASKET",
                                                      res["basket"])]:
        curve = " ".join(
            f"{lag}h={'n/a' if v is None else f'{v:.3f}'}"
            for lag, v in a["acf"].items())
        lines.append(
            f"ACF {label}: apr={a['apr_pct']:.2f}% {curve} "
            f"half_life={a['half_life_label']}")
    return lines
