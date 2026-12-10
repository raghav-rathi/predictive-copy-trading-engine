"""Core math for the cost-breakeven sweep (pure functions, no I/O).

- ``summarise_trades``: trade-frame aggregates incl. expectancy in
  bp/trade (mean of net_pnl / entry_notional).
- ``breakeven_rt_bp``: linear interpolation of net vs round-trip
  cost across the sign-change bracket.
- ``sharpe_maxdd``: hourly-equity Sharpe / max drawdown.
- ``evaluate_gate``: the pre-registered 25/15/15bp robustness gate
  (see CALIBRATION.md).
"""

import math

import numpy as np
import pandas as pd

GATE_COMBINED_BP = 25.0
GATE_UNDERLYING_BP = 15.0
REFERENCE_RT_BP = 9.0  # haircut graduation model


def summarise_trades(trades: pd.DataFrame) -> dict:
    """Aggregates from a harness trade frame (may be empty)."""
    if trades is None or len(trades) == 0 or "net_pnl" not in trades.columns:
        return {
            "trades": 0, "wins": 0, "win_rate": 0.0,
            "net_pnl_usd": 0.0, "gross_pnl_usd": 0.0, "total_fees_usd": 0.0,
            "profit_factor": 0.0, "expectancy_usd": 0.0,
            "expectancy_bp_per_trade": 0.0, "gross_bp_per_trade": 0.0,
            "avg_entry_notional_usd": 0.0,
        }
    net = trades["net_pnl"].to_numpy(dtype=float)
    gross = trades["gross_pnl"].to_numpy(dtype=float)
    fees = trades["fees_usd"].to_numpy(dtype=float)
    notional = (
        trades["entry_px"].to_numpy(dtype=float)
        * trades["qty"].to_numpy(dtype=float)
    )
    wins = net > 0
    gross_win = float(net[wins].sum())
    gross_loss = float(-net[~wins].sum())
    safe_notional = np.where(notional > 0, notional, np.nan)
    return {
        "trades": int(len(net)),
        "wins": int(wins.sum()),
        "win_rate": float(wins.mean()),
        "net_pnl_usd": float(net.sum()),
        "gross_pnl_usd": float(gross.sum()),
        "total_fees_usd": float(fees.sum()),
        "profit_factor": (
            gross_win / gross_loss if gross_loss > 0
            else (float("inf") if gross_win > 0 else 0.0)
        ),
        "expectancy_usd": float(net.mean()),
        "expectancy_bp_per_trade": float(np.nanmean(net / safe_notional) * 1e4),
        "gross_bp_per_trade": float(np.nanmean(gross / safe_notional) * 1e4),
        "avg_entry_notional_usd": float(np.nanmean(safe_notional)),
    }


def sharpe_maxdd(equity: pd.Series, bars_per_year: int = 8760):
    """Annualised Sharpe (hourly bars) and max drawdown % (<= 0)."""
    eq = equity.to_numpy(dtype=float)
    if len(eq) < 2:
        return 0.0, 0.0
    rets = np.diff(eq) / eq[:-1]
    sd = float(np.std(rets, ddof=1)) if len(rets) > 1 else 0.0
    sharpe = float(np.mean(rets) / sd * math.sqrt(bars_per_year)) if sd > 0 else 0.0
    peak = np.maximum.accumulate(eq)
    max_dd = float(np.min((eq - peak) / peak) * 100.0)
    return sharpe, max_dd


def sign_change_bracket(points):
    """First (rt_lo, net_lo, rt_hi, net_hi) where net crosses + to -.

    ``points`` is an iterable of (rt_bp, net_usd). Returns None if
    net never crosses from positive to negative over the points
    (already negative at the cheapest cost, or still positive at
    the most expensive).
    """
    pts = sorted((float(rt), float(net)) for rt, net in points)
    for (rt_lo, net_lo), (rt_hi, net_hi) in zip(pts, pts[1:]):
        if net_lo > 0 >= net_hi:
            return rt_lo, net_lo, rt_hi, net_hi
    return None


def breakeven_rt_bp(points):
    """Interpolated RT bp where net = 0, or None if no crossing.

    Linear interpolation between the bracketing points. An exact
    zero at a grid point is returned as that point.
    """
    pts = sorted((float(rt), float(net)) for rt, net in points)
    for rt, net in pts:
        if net == 0.0:
            return rt
    bracket = sign_change_bracket(pts)
    if bracket is None:
        return None
    rt_lo, net_lo, rt_hi, net_hi = bracket
    if net_lo == net_hi:
        return rt_lo
    frac = net_lo / (net_lo - net_hi)
    return rt_lo + frac * (rt_hi - rt_lo)


def margin_of_safety(breakeven_bp, reference_bp: float = REFERENCE_RT_BP) -> dict:
    """Distance from the reference cost model to breakeven."""
    if breakeven_bp is None:
        return {"margin_bp": None, "margin_multiple": None}
    return {
        "margin_bp": float(breakeven_bp - reference_bp),
        "margin_multiple": float(breakeven_bp / reference_bp),
    }


def evaluate_gate(breakevens: dict) -> dict:
    """Pre-registered gate: combined >= 25bp AND each underlying >= 15bp.

    ``breakevens`` maps slug -> breakeven bp or None. A None (no
    crossing inside 0..60bp) fails unless it means 'still positive
    at 60bp' — the caller passes float('inf') for that case, which
    passes any finite bar. A book already negative at 0bp should be
    passed as a value <= 0 and fails.
    """
    combined = breakevens.get("combined")
    dowe = breakevens.get("day_of_week_effect")
    hammer = breakevens.get("hammer")

    def _ge(value, bar):
        return bool(value is not None and value >= bar)

    checks = {
        "combined_ge_25bp": _ge(combined, GATE_COMBINED_BP),
        "day_of_week_effect_ge_15bp": _ge(dowe, GATE_UNDERLYING_BP),
        "hammer_ge_15bp": _ge(hammer, GATE_UNDERLYING_BP),
    }
    return {**checks, "passes": bool(all(checks.values()))}
