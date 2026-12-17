"""Breakeven spot drag for always-on funding carry (batch 68).

Solves drag*(target APR) per coin and for the equal-weight
basket under carry_deployment accounting. Net APR is affine in
drag, so the solution is exact, not a search. Gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from strategies.carry_breakeven_drag import risk as R

REPO_ROOT = Path(__file__).resolve().parents[2]
FUNDING_DIR = REPO_ROOT / "data" / "funding"

__all__ = ["analyze", "summary_lines", "audit_series", "load_funding",
           "run_audit", "breakeven_drag_pct"]


def _iso(t_ms: int) -> str:
    return datetime.fromtimestamp(
        t_ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def breakeven_drag_pct(gross_apr_pct: float, round_trip_apr_pct: float,
                       target_apr_pct: float) -> float:
    """Drag APR at which net APR == target (affine, exact)."""
    return gross_apr_pct - round_trip_apr_pct - target_apr_pct


def audit_series(label: str, t_ms, rates,
                 window_start_ms: int = R.WINDOW_START_MS,
                 window_end_ms: int = R.WINDOW_END_MS,
                 notional: float = R.NOTIONAL_USD) -> dict:
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    m = (t >= window_start_ms) & (t < window_end_ms)
    t, r = t[m], r[m]
    window_hours = (window_end_ms - window_start_ms) / R.HOUR_MS
    years = window_hours / R.HOURS_PER_YEAR
    gross_usd = float(notional * r.sum())
    gross_apr = gross_usd / notional / years * 100.0 if years else 0.0
    rt_apr = (R.ROUND_TRIP_BP / 100.0) / years if years else 0.0
    sweep = {}
    for drag in R.DRAG_SWEEP_APR_PCT:
        sweep[f"drag_{drag:g}pct"] = {
            "spot_drag_apr_pct": drag,
            "net_apr_pct": gross_apr - rt_apr - drag,
        }
    return {
        "label": label,
        "hours_in_window": int(len(r)),
        "window_hours": window_hours,
        "coverage_share": len(r) / window_hours if window_hours else 0.0,
        "gross_funding_usd": gross_usd,
        "gross_apr_pct": gross_apr,
        "round_trip_apr_pct": rt_apr,
        "breakeven_drag_zero_pct": breakeven_drag_pct(gross_apr, rt_apr, 0.0),
        "breakeven_drag_at_target_pct": breakeven_drag_pct(
            gross_apr, rt_apr, R.GATE_TARGET_APR_PCT),
        "target_apr_pct": R.GATE_TARGET_APR_PCT,
        "negative_share": float((r < 0).mean()) if len(r) else 0.0,
        "sweep": sweep,
    }


def _basket(series: dict, coins) -> dict:
    frames = []
    for c in coins:
        t, r = series[c]
        t, r = np.asarray(t, np.int64), np.asarray(r, float)
        m = (t >= R.WINDOW_START_MS) & (t < R.WINDOW_END_MS)
        frames.append(pd.Series(r[m], index=t[m], name=c))
    joined = pd.concat(frames, axis=1, join="inner").sort_index()
    return audit_series("BASKET_" + "+".join(coins),
                        joined.index.to_numpy(),
                        joined.mean(axis=1).to_numpy())


def analyze(series: dict) -> dict:
    per_coin = {c: audit_series(c, *series[c]) for c in R.COINS}
    basket = _basket(series, R.COINS)
    gate = {
        "basket_drag_at_target_pct": basket["breakeven_drag_at_target_pct"],
        "min_basket_drag_at_target_pct": R.GATE_MIN_BASKET_DRAG_AT_TARGET_PCT,
        "target_apr_pct": R.GATE_TARGET_APR_PCT,
        "per_coin_breakeven_zero_pct": {
            c: per_coin[c]["breakeven_drag_zero_pct"] for c in R.COINS},
        "all_coins_positive_breakeven": bool(
            all(per_coin[c]["breakeven_drag_zero_pct"] > 0 for c in R.COINS)),
    }
    gate["passes"] = bool(
        gate["basket_drag_at_target_pct"] >= R.GATE_MIN_BASKET_DRAG_AT_TARGET_PCT
        and gate["all_coins_positive_breakeven"])
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms_exclusive": R.WINDOW_END_MS,
                   "start": _iso(R.WINDOW_START_MS),
                   "end_exclusive": _iso(R.WINDOW_END_MS),
                   "hours": (R.WINDOW_END_MS - R.WINDOW_START_MS) / R.HOUR_MS},
        "per_coin": per_coin,
        "basket": basket,
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
        "caveats": [
            "Upper bound: realised spot-leg basis PnL unmodelled.",
            "APR on $10k notional; total capital is spot + perp "
            "margin (~half the APR at 1x; batch 67 caps HYPE ~1x).",
            "One window, one funding regime; not forward evidence.",
        ],
    }


def load_funding(coin: str, funding_dir=FUNDING_DIR):
    df = pd.read_csv(Path(funding_dir) / f"{coin}_1h.csv")
    df = df.sort_values("t").drop_duplicates(subset="t", keep="last")
    return (df["t"].to_numpy(dtype=np.int64),
            df["funding_rate"].to_numpy(dtype=float))


def run_audit(funding_dir=FUNDING_DIR) -> dict:
    return analyze({c: load_funding(c, funding_dir) for c in R.COINS})


def _row(a: dict) -> str:
    return (f"{a['label']}: hours={a['hours_in_window']} "
            f"grossAPR={a['gross_apr_pct']:.2f}% "
            f"breakevenDrag0={a['breakeven_drag_zero_pct']:.2f}% "
            f"dragAt4.5={a['breakeven_drag_at_target_pct']:.2f}% "
            f"netAPR@drag2={a['sweep']['drag_2pct']['net_apr_pct']:.2f}% "
            f"netAPR@drag5={a['sweep']['drag_5pct']['net_apr_pct']:.2f}% "
            f"negShare={a['negative_share']:.3f}")


def summary_lines(a: dict) -> list:
    lines = [_row(a["per_coin"][c]) for c in R.COINS]
    lines.append(_row(a["basket"]))
    return lines
