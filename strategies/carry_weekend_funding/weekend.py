"""Weekend vs weekday funding (batch 69).

Does funding income collapse when TradFi is closed (Sat/Sun
UTC)? If weekends pay near zero, a 7-day carry hold earns a
5-day rate and headline APR overstates the hold. Gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.carry_weekend_funding import risk as R
from strategies.carry_weekend_funding.funding_loader import load_funding

__all__ = ["analyze_series", "run_audit", "summary_lines", "is_weekend"]


def is_weekend(t_ms):
    """True for Sat/Sun UTC hour-opens."""
    dow = pd.to_datetime(np.asarray(t_ms), unit="ms", utc=True).dayofweek
    return np.asarray(dow) >= 5


def _apr(rates):
    r = np.asarray(rates, dtype=float)
    return float(r.mean() * R.HOURS_PER_YEAR * 100.0) if len(r) else 0.0


def analyze_series(label, t_ms, rates):
    r = np.asarray(rates, dtype=float)
    wknd = is_weekend(t_ms)
    wd, we = r[~wknd], r[wknd]
    wd_apr, we_apr = _apr(wd), _apr(we)
    return {"label": label, "hours": int(len(r)),
            "weekday_hours": int(len(wd)), "weekend_hours": int(len(we)),
            "weekday_apr_pct": wd_apr, "weekend_apr_pct": we_apr,
            "all_apr_pct": _apr(r),
            "weekend_over_weekday": (we_apr / wd_apr) if wd_apr else 0.0,
            "weekday_positive_share": float((wd > 0).mean()) if len(wd) else 0.0,
            "weekend_positive_share": float((we > 0).mean()) if len(we) else 0.0}


def run_audit(funding_dir=None):
    per_coin = {}
    all_t, all_r = [], []
    for coin in R.COINS:
        t, r = load_funding(coin, funding_dir) if funding_dir else load_funding(coin)
        per_coin[coin] = analyze_series(coin, t, r)
        all_t.append(t)
        all_r.append(r)
    basket = analyze_series("BASKET", np.concatenate(all_t),
                            np.concatenate(all_r))
    gate = {"basket_weekend_apr_pct": basket["weekend_apr_pct"],
            "basket_weekday_apr_pct": basket["weekday_apr_pct"],
            "weekend_over_weekday": basket["weekend_over_weekday"],
            "min_weekend_over_weekday": R.GATE_MIN_WEEKEND_OVER_WEEKDAY,
            "passes": bool(basket["weekend_apr_pct"] > 0
                           and basket["weekend_over_weekday"]
                           >= R.GATE_MIN_WEEKEND_OVER_WEEKDAY)}
    return {"window": {"start_ms": R.WINDOW_START_MS, "end_ms": R.WINDOW_END_MS},
            "per_coin": per_coin, "basket": basket, "gate": gate,
            "verdict": "PASS" if gate["passes"] else "FAIL"}


def summary_lines(res):
    lines = []
    for label, a in list(res["per_coin"].items()) + [("BASKET", res["basket"])]:
        lines.append(f"WEEKEND {label}: weekdayAPR={a['weekday_apr_pct']:.2f}% "
                     f"weekendAPR={a['weekend_apr_pct']:.2f}% "
                     f"ratio={a['weekend_over_weekday']:.2f} "
                     f"posShare wd={100 * a['weekday_positive_share']:.0f}% "
                     f"we={100 * a['weekend_positive_share']:.0f}%")
    return lines
