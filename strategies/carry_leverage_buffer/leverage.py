"""Carry liquidation-buffer analysis (batch 67).

Delta-neutral carry (long spot / short perp): economically
hedged, but the short perp leg liquidates if price rises
faster than margin can be topped up from the spot side.
Per coin: worst adverse 7-day (168h) close-to-close rise in
the window (adverse = up, against the short perp), an
intraperiod high-based sensitivity, liquidation distance at
1x/2x/3x (approx 1/leverage - 0.5% maintenance buffer),
margin needed so the worst 7d move consumes <50% of margin,
and funding APR (carry_coin_concentration conventions: 11bp
maker round trip once, spot-drag scenarios, headline 2%)
expressed as return on margin at 2x and on total capital
(spot + margin). Pairs require both timestamps exactly 168h
apart on the hourly grid. Gate pre-registered in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from strategies.carry_leverage_buffer import risk as R

REPO_ROOT = Path(__file__).resolve().parents[2]
CANDLE_DIR = REPO_ROOT / "data" / "candles"
FUNDING_DIR = REPO_ROOT / "data" / "funding"

__all__ = ["analyze", "summary_lines", "audit_coin", "load_candles",
           "load_funding", "run_audit", "liquidation_distance",
           "required_margin_fraction", "worst_adverse_move"]


def _iso(t_ms: int) -> str:
    return datetime.fromtimestamp(
        t_ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def liquidation_distance(leverage: float,
                         maintenance: float = R.MAINTENANCE_BUFFER) -> float:
    """Approx adverse move (fraction of entry) that liquidates."""
    return 1.0 / leverage - maintenance


def required_margin_fraction(worst_move: float,
                             limit: float = R.MARGIN_CONSUMPTION_LIMIT) -> float:
    """Margin/notional so worst_move consumes < `limit` of margin.

    Consumption = worst_move / margin_fraction < limit, so
    margin_fraction > worst_move / limit. Returns the boundary.
    """
    return worst_move / limit


def _grid(t_ms, values, window_start_ms, window_end_ms):
    n = int(round((window_end_ms - window_start_ms) / R.HOUR_MS))
    grid = np.full(n, np.nan)
    t = np.asarray(t_ms, dtype=np.int64)
    v = np.asarray(values, dtype=float)
    m = (t >= window_start_ms) & (t < window_end_ms)
    idx = ((t[m] - window_start_ms) // R.HOUR_MS).astype(int)
    on_grid = (t[m] - window_start_ms) % R.HOUR_MS == 0
    grid[idx[on_grid]] = v[m][on_grid]
    return grid


def worst_adverse_move(t_ms, closes, highs=None,
                       horizon_h: int = R.HORIZON_H,
                       window_start_ms: int = R.WINDOW_START_MS,
                       window_end_ms: int = R.WINDOW_END_MS) -> dict:
    """Worst 168h rise: close-to-close, plus high-based sensitivity."""
    close = _grid(t_ms, closes, window_start_ms, window_end_ms)
    a, b = close[:-horizon_h], close[horizon_h:]
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0)
    moves = np.where(ok, b / np.where(a > 0, a, 1.0) - 1.0, -np.inf)
    i = int(np.argmax(moves))
    out = {
        "horizon_h": horizon_h,
        "pairs": int(ok.sum()),
        "worst_move": float(moves[i]),
        "worst_move_pct": float(moves[i] * 100.0),
        "start_ms": int(window_start_ms + i * R.HOUR_MS),
        "start": _iso(window_start_ms + i * R.HOUR_MS),
        "end_ms": int(window_start_ms + (i + horizon_h) * R.HOUR_MS),
        "end": _iso(window_start_ms + (i + horizon_h) * R.HOUR_MS),
        "start_close": float(a[i]),
        "end_close": float(b[i]),
        "best_move_pct": float(np.min(moves[ok]) * 100.0) if ok.any() else None,
    }
    if highs is not None:
        high = _grid(t_ms, highs, window_start_ms, window_end_ms)
        worst_high, worst_high_i = -np.inf, None
        for j in range(len(close) - horizon_h):
            if not np.isfinite(close[j]) or close[j] <= 0:
                continue
            window_highs = high[j + 1:j + horizon_h + 1]
            if not np.isfinite(window_highs).any():
                continue
            mv = np.nanmax(window_highs) / close[j] - 1.0
            if mv > worst_high:
                worst_high, worst_high_i = float(mv), j
        out["worst_intraperiod_high_move_pct"] = (
            worst_high * 100.0 if worst_high_i is not None else None)
        out["worst_intraperiod_high_start"] = (
            _iso(window_start_ms + worst_high_i * R.HOUR_MS)
            if worst_high_i is not None else None)
    return out


def _funding_apr(t_ms, rates) -> dict:
    grid = _grid(t_ms, rates, R.WINDOW_START_MS, R.WINDOW_END_MS)
    present = grid[np.isfinite(grid)]
    years = len(grid) / R.HOURS_PER_YEAR
    gross_usd = float(R.NOTIONAL_USD * present.sum())
    rt_cost = R.NOTIONAL_USD * R.ROUND_TRIP_BP / 10_000.0
    scenarios = {}
    for drag in R.SPOT_DRAG_APR_PCT:
        net_usd = gross_usd - rt_cost - R.NOTIONAL_USD * drag / 100.0 * years
        scenarios[f"drag_{drag:g}pct"] = {
            "spot_drag_apr_pct": drag,
            "net_usd": net_usd,
            "net_apr_pct": net_usd / R.NOTIONAL_USD / years * 100.0,
        }
    return {
        "hours_in_window": int(len(present)),
        "gross_funding_usd_per_10k": gross_usd,
        "gross_apr_pct": gross_usd / R.NOTIONAL_USD / years * 100.0,
        "scenarios": scenarios,
    }


def audit_coin(label: str, candle_t, closes, highs,
               funding_t, funding_rates) -> dict:
    worst = worst_adverse_move(candle_t, closes, highs)
    funding = _funding_apr(funding_t, funding_rates)
    gate_key = f"drag_{R.GATE_SPOT_DRAG_APR_PCT:g}pct"
    net_apr = funding["scenarios"][gate_key]["net_apr_pct"]
    move = worst["worst_move"]
    req_margin = required_margin_fraction(move)
    lev_rows = {}
    for lev in R.LEVERAGES:
        dist = liquidation_distance(lev)
        margin_frac = 1.0 / lev
        lev_rows[f"{lev:g}x"] = {
            "leverage": lev,
            "margin_fraction_of_notional": margin_frac,
            "margin_usd_per_10k": R.NOTIONAL_USD * margin_frac,
            "liquidation_distance": dist,
            "liquidation_distance_pct": dist * 100.0,
            "distance_over_worst_move": dist / move if move > 0 else None,
            "worst_move_margin_consumption": move / margin_frac,
            "survives_worst_move": bool(dist > move),
        }
    gate_row = lev_rows[f"{R.GATE_LEVERAGE:g}x"]
    return {
        "label": label,
        "worst_7d_adverse": worst,
        "funding": funding,
        "net_apr_pct_at_gate_drag": net_apr,
        "liquidation": lev_rows,
        "required_margin_fraction_of_notional": req_margin,
        "required_margin_pct_of_notional": req_margin * 100.0,
        "required_margin_usd_per_10k": R.NOTIONAL_USD * req_margin,
        "max_leverage_for_consumption_limit": (
            1.0 / req_margin if req_margin > 0 else None),
        "return_on_margin_at_2x_pct": net_apr * R.GATE_LEVERAGE,
        "return_on_total_capital_at_2x_pct": (
            net_apr / (1.0 + 1.0 / R.GATE_LEVERAGE)),
        "annual_net_funding_usd_per_10k": (
            R.NOTIONAL_USD * net_apr / 100.0),
        "years_of_net_funding_to_cover_required_margin": (
            req_margin / (net_apr / 100.0) if net_apr > 0 else None),
        "gate_coin_passes": bool(
            gate_row["liquidation_distance"]
            > R.GATE_SAFETY_MULTIPLE * move),
    }


def analyze(candles: dict, funding: dict) -> dict:
    """candles: {coin: (t, close, high)}; funding: {coin: (t, rate)}."""
    per_coin = {c: audit_coin(c, *candles[c], *funding[c]) for c in R.COINS}
    gate = {
        "leverage": R.GATE_LEVERAGE,
        "liquidation_distance_pct": (
            liquidation_distance(R.GATE_LEVERAGE) * 100.0),
        "safety_multiple": R.GATE_SAFETY_MULTIPLE,
        "distance_over_worst_move_by_coin": {
            c: per_coin[c]["liquidation"][f"{R.GATE_LEVERAGE:g}x"]
            ["distance_over_worst_move"] for c in R.COINS},
        "worst_move_pct_by_coin": {
            c: per_coin[c]["worst_7d_adverse"]["worst_move_pct"]
            for c in R.COINS},
        "coins_passing": [c for c in R.COINS
                          if per_coin[c]["gate_coin_passes"]],
    }
    gate["passes"] = bool(len(gate["coins_passing"]) == len(R.COINS))
    worst_coin = max(R.COINS, key=lambda c: per_coin[c]
                     ["worst_7d_adverse"]["worst_move"])
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms_exclusive": R.WINDOW_END_MS,
                   "start": _iso(R.WINDOW_START_MS),
                   "end_exclusive": _iso(R.WINDOW_END_MS),
                   "hours": (R.WINDOW_END_MS - R.WINDOW_START_MS) / R.HOUR_MS},
        "cost_model": {
            "round_trip_bp_once": R.ROUND_TRIP_BP,
            "detail": "maker both legs once (carry_coin_concentration "
                      "convention); liquidation distance approx "
                      "1/leverage - 0.5% maintenance buffer",
            "spot_drag_scenarios_apr_pct": list(R.SPOT_DRAG_APR_PCT),
            "gate_spot_drag_apr_pct": R.GATE_SPOT_DRAG_APR_PCT,
            "notional_usd": R.NOTIONAL_USD,
            "maintenance_buffer_pct": R.MAINTENANCE_BUFFER * 100.0,
        },
        "books": per_coin,
        "per_coin": per_coin,
        "summary": {
            "worst_coin_by_7d_adverse_move": worst_coin,
            "worst_move_pct_by_coin": gate["worst_move_pct_by_coin"],
            "required_margin_pct_of_notional_by_coin": {
                c: per_coin[c]["required_margin_pct_of_notional"]
                for c in R.COINS},
            "net_apr_pct_at_gate_drag_by_coin": {
                c: per_coin[c]["net_apr_pct_at_gate_drag"] for c in R.COINS},
            "return_on_margin_at_2x_pct_by_coin": {
                c: per_coin[c]["return_on_margin_at_2x_pct"]
                for c in R.COINS},
        },
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
        "caveats": [
            "Liquidation distance is the textbook approximation "
            "(1/leverage - 0.5%); venue maintenance tiers, mark-price "
            "vs last-price, funding accrual and ADL are unmodelled.",
            "Worst observed 7d move is a sample maximum, not a bound: "
            "the next rally can exceed it, and intraperiod highs "
            "already exceed close-to-close moves.",
            "Delta-neutral in economics, not in liquidity: the spot "
            "gain does not automatically top up perp margin.",
            "Funding APR is an upper bound (spot basis unmodelled); "
            "return on margin ignores the spot leg's capital, "
            "return on total capital includes it.",
        ],
    }


def load_candles(coin: str, candle_dir=CANDLE_DIR):
    df = pd.read_csv(Path(candle_dir) / f"{coin}_1h.csv")
    df = df.sort_values("t").drop_duplicates(subset="t", keep="last")
    return (df["t"].to_numpy(dtype=np.int64),
            df["c"].to_numpy(dtype=float),
            df["h"].to_numpy(dtype=float))


def load_funding(coin: str, funding_dir=FUNDING_DIR):
    df = pd.read_csv(Path(funding_dir) / f"{coin}_1h.csv")
    df = df.sort_values("t").drop_duplicates(subset="t", keep="last")
    return (df["t"].to_numpy(dtype=np.int64),
            df["funding_rate"].to_numpy(dtype=float))


def run_audit(candle_dir=CANDLE_DIR, funding_dir=FUNDING_DIR) -> dict:
    return analyze({c: load_candles(c, candle_dir) for c in R.COINS},
                   {c: load_funding(c, funding_dir) for c in R.COINS})


def summary_lines(a: dict) -> list:
    lines = []
    for c in R.COINS:
        m = a["per_coin"][c]
        w = m["worst_7d_adverse"]
        g = m["liquidation"][f"{R.GATE_LEVERAGE:g}x"]
        lines.append(
            f"{c}: worst7d=+{w['worst_move_pct']:.2f}% "
            f"({w['start']}..{w['end']}) "
            f"highSens=+{w['worst_intraperiod_high_move_pct']:.2f}% "
            f"liqDist2x={g['liquidation_distance_pct']:.1f}% "
            f"dist/worst={g['distance_over_worst_move']:.2f} "
            f"marginConsumed2x={g['worst_move_margin_consumption']:.1%} "
            f"reqMargin={m['required_margin_pct_of_notional']:.1f}%notional "
            f"netAPR@2%={m['net_apr_pct_at_gate_drag']:.2f}% "
            f"retOnMargin2x={m['return_on_margin_at_2x_pct']:.2f}% "
            f"gateCoin={'PASS' if m['gate_coin_passes'] else 'FAIL'}")
    return lines
