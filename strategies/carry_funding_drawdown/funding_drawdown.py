"""Funding-income equity drawdown for carry (batch 73).

Always-on delta-neutral carry (long spot / short perp) collects
hourly funding when positive, pays when negative. This unit
asks how deep and how long the cumulative funding-income
equity curve draws down, gross and after a 2%/yr spot-drag
sensitivity accrued hourly on notional.
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np

from strategies.carry_funding_drawdown import risk as R
from strategies.carry_funding_drawdown.funding_loader import load_aligned

__all__ = ["analyze_series", "equity_stats", "run_audit", "summary_lines"]


def _iso(t_ms):
    if t_ms is None:
        return None
    return datetime.fromtimestamp(int(t_ms) / 1000.0,
                                  tz=timezone.utc).isoformat()


def equity_stats(income_usd, t_ms, notional_usd):
    """Drawdown stats of a cumulative-income curve starting at $0.

    The $0 start is the initial peak, so early losses draw down
    from zero. Underwater = equity strictly below running peak.
    """
    inc = np.asarray(income_usd, dtype=float)
    t = np.asarray(t_ms, dtype=np.int64)
    if len(inc) == 0:
        return {"final_equity_usd": 0.0, "peak_equity_usd": 0.0,
                "max_drawdown_usd": 0.0,
                "max_drawdown_pct_of_notional": 0.0,
                "max_dd_peak_t_ms": None, "max_dd_trough_t_ms": None,
                "max_dd_peak_utc": None, "max_dd_trough_utc": None,
                "max_dd_peak_to_trough_hours": 0,
                "longest_underwater_hours": 0,
                "longest_underwater_start_utc": None,
                "longest_underwater_end_utc": None,
                "underwater_hours_total": 0,
                "underwater_at_end": False,
                "current_drawdown_usd": 0.0}
    equity = np.cumsum(inc)
    # Running peak including the $0 start; peak index -1 = start.
    peak = np.maximum.accumulate(np.concatenate([[0.0], equity]))[1:]
    dd = peak - equity
    trough = int(np.argmax(dd))
    max_dd = float(dd[trough])
    # Peak that set this drawdown: last index <= trough at peak
    # level, or the $0 start if the peak is the initial zero.
    if peak[trough] <= 0.0:
        peak_idx = -1
    else:
        hits = np.flatnonzero(equity[:trough + 1] >= peak[trough])
        peak_idx = int(hits[-1]) if len(hits) else -1
    peak_t = int(t[peak_idx]) if peak_idx >= 0 else None
    trough_t = int(t[trough]) if max_dd > 0 else None

    underwater = equity < peak
    longest = run = 0
    longest_start = longest_end = run_start = None
    for i, uw in enumerate(underwater):
        if uw:
            if run == 0:
                run_start = i
            run += 1
            if run > longest:
                longest, longest_start, longest_end = run, run_start, i
        else:
            run = 0
    return {
        "final_equity_usd": float(equity[-1]),
        "peak_equity_usd": float(max(0.0, equity.max())),
        "max_drawdown_usd": max_dd,
        "max_drawdown_pct_of_notional":
            max_dd / notional_usd * 100.0 if notional_usd else 0.0,
        "max_dd_peak_t_ms": peak_t,
        "max_dd_trough_t_ms": trough_t,
        "max_dd_peak_utc": _iso(peak_t),
        "max_dd_trough_utc": _iso(trough_t),
        "max_dd_peak_to_trough_hours":
            int(trough - peak_idx) if max_dd > 0 else 0,
        "longest_underwater_hours": int(longest),
        "longest_underwater_start_utc":
            _iso(t[longest_start]) if longest_start is not None else None,
        "longest_underwater_end_utc":
            _iso(t[longest_end]) if longest_end is not None else None,
        "underwater_hours_total": int(underwater.sum()),
        "underwater_at_end": bool(underwater[-1]),
        "current_drawdown_usd": float(dd[-1]),
    }


def analyze_series(label, t_ms, rates, notional_usd=R.NOTIONAL_USD):
    """Gross and after-drag funding-income drawdown for one series."""
    r = np.asarray(rates, dtype=float)
    t = np.asarray(t_ms, dtype=np.int64)
    income = r * notional_usd
    drag_per_hour = notional_usd * R.SPOT_DRAG_APR / R.HOURS_PER_YEAR
    return {
        "label": label,
        "hours": int(len(r)),
        "notional_usd": float(notional_usd),
        "apr_pct": float(r.mean() * R.HOURS_PER_YEAR * 100.0) if len(r) else 0.0,
        "apr_after_drag_pct":
            float(r.mean() * R.HOURS_PER_YEAR * 100.0
                  - R.SPOT_DRAG_APR * 100.0) if len(r) else 0.0,
        "net_income_usd": float(income.sum()),
        "drag_per_hour_usd": float(drag_per_hour),
        "total_drag_usd": float(drag_per_hour * len(r)),
        "gross": equity_stats(income, t, notional_usd),
        "after_drag": equity_stats(income - drag_per_hour, t,
                                   notional_usd),
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    per_coin = {c: analyze_series(c, t, rates[:, i])
                for i, c in enumerate(R.COINS)}
    basket_notional = R.NOTIONAL_USD * len(R.COINS)
    basket = analyze_series("BASKET", t, rates.mean(axis=1),
                            notional_usd=basket_notional)
    dd_pct = basket["after_drag"]["max_drawdown_pct_of_notional"]
    passes = bool(len(t) > 0
                  and dd_pct <= R.GATE_MAX_DD_AFTER_DRAG_PCT_OF_NOTIONAL)
    gate = {"basket_max_dd_after_drag_usd":
                basket["after_drag"]["max_drawdown_usd"],
            "basket_max_dd_after_drag_pct_of_notional": dd_pct,
            "basket_notional_usd": basket_notional,
            "max_dd_after_drag_pct_of_notional":
                R.GATE_MAX_DD_AFTER_DRAG_PCT_OF_NOTIONAL,
            "max_dd_after_drag_usd":
                basket_notional
                * R.GATE_MAX_DD_AFTER_DRAG_PCT_OF_NOTIONAL / 100.0,
            "spot_drag_apr_pct": R.SPOT_DRAG_APR * 100.0,
            "passes": passes}
    if len(t) == 0:
        gate["reason"] = "empty series"
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "per_coin": per_coin, "basket": basket,
            "basket_apr_pct": basket["apr_pct"],
            "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    lines = []
    for label, a in list(res["per_coin"].items()) + [("BASKET", res["basket"])]:
        g, d = a["gross"], a["after_drag"]
        lines.append(
            f"DRAWDOWN {label}: apr={a['apr_pct']:.2f}% "
            f"net=${a['net_income_usd']:.0f} "
            f"maxDD=${g['max_drawdown_usd']:.2f}"
            f"({g['max_drawdown_pct_of_notional']:.3f}% notional) "
            f"underwater_max={g['longest_underwater_hours']}h "
            f"after2%drag: maxDD=${d['max_drawdown_usd']:.2f}"
            f"({d['max_drawdown_pct_of_notional']:.3f}%) "
            f"underwater_max={d['longest_underwater_hours']}h "
            f"final=${d['final_equity_usd']:.0f}")
    return lines
