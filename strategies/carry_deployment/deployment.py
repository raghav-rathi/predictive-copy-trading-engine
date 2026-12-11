"""Always-on funding-carry deployment-risk audit (batch 62).

Batch 61 (carry_frontier) showed always-on carry beat every
selective trigger in-window, at upper-bound accounting. This unit
audits deploying that book: per coin and equal-weight basket
(short perp + long spot, collect hourly funding),

  * gross funding APR over the window;
  * maker entry/exit cost (11bp RT once) amortised;
  * net APR under spot-leg drag scenarios 0% / 2% / 5% APR;
  * negative-funding episodes: longest r<0 streak, worst rolling
    7d (168h) and 30d (720h) funding;
  * basis stress: PnL of a +/-2% / +/-5% perp-spot basis shock
    on $10k, and years of gate-scenario net carry to recover it;
  * liquidation buffer at 1x / 2x perp leverage (isolated margin,
    maintenance ignored = upper-bound buffer), plus APR on total
    deployed capital (spot + perp margin).

Gate (pre-registered in CALIBRATION.md): PASS only if basket net
APR > 4.5% after 2% spot drag AND worst rolling-30d net funding
(funding minus 2% drag pro-rated) > -1% of capital.

Upper bound: realised spot basis PnL, maker non-fill, ADL and
downtime are unmodelled (see CALIBRATION.md). Paper only.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from strategies.carry_deployment import risk as R

REPO_ROOT = Path(__file__).resolve().parents[2]
FUNDING_DIR = REPO_ROOT / "data" / "funding"


def _iso(t_ms: int) -> str:
    return datetime.fromtimestamp(t_ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def _rolling_min_sum(rates: np.ndarray, window: int):
    """(min rolling sum, start idx) over contiguous `window` slices."""
    r = np.asarray(rates, dtype=float)
    if len(r) < window:
        return None, None
    cs = np.concatenate([[0.0], np.cumsum(r)])
    sums = cs[window:] - cs[:-window]
    i = int(np.argmin(sums))
    return float(sums[i]), i


def negative_streaks(t_ms, rates) -> dict:
    """Longest run of strictly-negative funding hours (gap breaks it)."""
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    best_len, best_start, cur_start = 0, None, None
    for i in range(len(r)):
        if r[i] < 0 and cur_start is not None and t[i] - t[i - 1] == R.HOUR_MS:
            pass  # streak continues
        elif r[i] < 0:
            cur_start = i
        else:
            cur_start = None
        if cur_start is not None and i - cur_start + 1 > best_len:
            best_len, best_start = i - cur_start + 1, cur_start
    if best_start is None:
        return {"longest_hours": 0, "longest_days": 0.0, "start": None,
                "end_exclusive": None, "cum_funding_pct_of_notional": 0.0,
                "negative_hours": 0, "negative_share": 0.0}
    seg = r[best_start:best_start + best_len]
    return {
        "longest_hours": int(best_len),
        "longest_days": best_len / 24.0,
        "start": _iso(int(t[best_start])),
        "end_exclusive": _iso(int(t[best_start + best_len - 1] + R.HOUR_MS)),
        "cum_funding_pct_of_notional": float(seg.sum() * 100.0),
        "negative_hours": int((r < 0).sum()),
        "negative_share": float((r < 0).mean()) if len(r) else 0.0,
    }


def audit_series(label: str, t_ms, rates,
                 window_start_ms: int = R.WINDOW_START_MS,
                 window_end_ms: int = R.WINDOW_END_MS,
                 notional: float = R.NOTIONAL_USD) -> dict:
    """Full deployment audit for one hourly funding series."""
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    in_window = (t >= window_start_ms) & (t < window_end_ms)
    t, r = t[in_window], r[in_window]
    window_hours = (window_end_ms - window_start_ms) / R.HOUR_MS
    years = window_hours / R.HOURS_PER_YEAR

    gross_usd = float(notional * r.sum())
    gross_apr = gross_usd / notional / years * 100.0 if years else 0.0
    rt_cost_usd = notional * R.ROUND_TRIP_BP / 10_000.0
    rt_apr_drag = rt_cost_usd / notional / years * 100.0 if years else 0.0

    scenarios = {}
    for drag in R.SPOT_DRAG_APR_PCT:
        net_usd = gross_usd - rt_cost_usd - notional * drag / 100.0 * years
        scenarios[f"drag_{drag:g}pct"] = {
            "spot_drag_apr_pct": drag,
            "net_usd": net_usd,
            "net_apr_pct": net_usd / notional / years * 100.0 if years else 0.0,
        }

    # Hourly net accrual at the gate drag (for Sharpe / DD / expectancy).
    hourly_net = notional * r - notional * R.GATE_SPOT_DRAG_APR_PCT / 100.0 \
        / R.HOURS_PER_YEAR
    cum = np.concatenate([[0.0], np.cumsum(hourly_net)]) - rt_cost_usd
    peak = np.maximum.accumulate(cum)
    max_dd_usd = float((cum - peak).min()) if len(cum) else 0.0
    sd = float(hourly_net.std(ddof=1)) if len(hourly_net) > 1 else 0.0
    sharpe = float(hourly_net.mean() / sd * math.sqrt(R.HOURS_PER_YEAR)) if sd > 0 else 0.0

    worst = {}
    for name, hours in (("7d", 168), ("30d", 720)):
        s, i = _rolling_min_sum(r, hours)
        if s is None:
            worst[name] = None
            continue
        drag_usd = notional * R.GATE_SPOT_DRAG_APR_PCT / 100.0 * hours / R.HOURS_PER_YEAR
        worst[name] = {
            "hours": hours,
            "start": _iso(int(t[i])),
            "end_exclusive": _iso(int(t[i + hours - 1] + R.HOUR_MS)),
            "funding_usd": float(notional * s),
            "funding_pct_of_notional": float(s * 100.0),
            "funding_apr_pct": float(s * R.HOURS_PER_YEAR / hours * 100.0),
            "net_after_gate_drag_usd": float(notional * s - drag_usd),
            "net_after_gate_drag_pct": float(s * 100.0
                                             - R.GATE_SPOT_DRAG_APR_PCT * hours
                                             / R.HOURS_PER_YEAR),
        }

    gate_net_apr = scenarios[f"drag_{R.GATE_SPOT_DRAG_APR_PCT:g}pct"]["net_apr_pct"]
    basis = {}
    for shock in R.BASIS_SHOCKS_PCT:
        # Perp richens vs spot by `shock`% -> short perp leg loses it.
        pnl_adverse = -notional * shock / 100.0
        basis[f"shock_{shock:g}pct"] = {
            "shock_pct": shock,
            "pnl_if_perp_richens_usd": pnl_adverse,
            "pnl_if_perp_cheapens_usd": -pnl_adverse,
            "years_of_gate_net_carry_to_recover": (
                abs(pnl_adverse) / (notional * gate_net_apr / 100.0)
                if gate_net_apr > 0 else None),
        }

    leverage = {}
    for lev in R.LEVERAGES:
        margin = notional / lev
        total_capital = notional + margin  # spot leg + perp margin
        leverage[f"lev_{lev:g}x"] = {
            "leverage": lev,
            "perp_margin_usd": margin,
            "total_capital_usd": total_capital,
            # Isolated short: adverse perp rise exhausting margin,
            # maintenance margin ignored (upper-bound buffer).
            "adverse_move_to_exhaust_margin_pct": 100.0 / lev,
            "gate_net_apr_on_total_capital_pct": (
                scenarios[f"drag_{R.GATE_SPOT_DRAG_APR_PCT:g}pct"]["net_usd"]
                / total_capital / years * 100.0 if years else 0.0),
        }

    return {
        "label": label,
        "hours_in_window": int(len(r)),
        "window_hours": window_hours,
        "coverage_share": len(r) / window_hours if window_hours else 0.0,
        "positive_share": float((r > 0).mean()) if len(r) else 0.0,
        "gross_funding_usd": gross_usd,
        "gross_apr_pct": gross_apr,
        "round_trip_cost_usd": rt_cost_usd,
        "round_trip_apr_drag_pct": rt_apr_drag,
        "scenarios": scenarios,
        "hourly_net_at_gate_drag": {
            "expectancy_usd_per_hour": float(hourly_net.mean()) if len(r) else 0.0,
            "expectancy_usd_per_day": float(hourly_net.mean() * 24) if len(r) else 0.0,
            "positive_hour_share": float((hourly_net > 0).mean()) if len(r) else 0.0,
            "sharpe_annualised": sharpe,
            "max_dd_usd": max_dd_usd,
            "max_dd_pct_of_notional": max_dd_usd / notional * 100.0,
        },
        "negative_episodes": negative_streaks(t, r),
        "worst_rolling": worst,
        "basis_stress": basis,
        "leverage": leverage,
    }


def evaluate_gate(basket: dict) -> dict:
    net_apr = basket["scenarios"][f"drag_{R.GATE_SPOT_DRAG_APR_PCT:g}pct"]["net_apr_pct"]
    worst30 = basket["worst_rolling"]["30d"]["net_after_gate_drag_pct"]
    cond_apr = bool(net_apr > R.GATE_BASKET_NET_APR_PCT)
    cond_worst = bool(worst30 > R.GATE_WORST_30D_NET_PCT)
    return {
        "basket_net_apr_after_2pct_drag": net_apr,
        "basket_net_apr_gt_4p5": cond_apr,
        "worst_30d_net_pct_of_capital": worst30,
        "worst_30d_net_gt_minus_1pct": cond_worst,
        "passes": bool(cond_apr and cond_worst),
    }


def load_funding(coin: str, funding_dir: str | Path = FUNDING_DIR):
    df = pd.read_csv(Path(funding_dir) / f"{coin}_1h.csv")
    df = df.sort_values("t").drop_duplicates(subset="t", keep="last")
    return (df["t"].to_numpy(dtype=np.int64),
            df["funding_rate"].to_numpy(dtype=float))


def run_audit(funding_dir: str | Path = FUNDING_DIR) -> dict:
    series = {c: load_funding(c, funding_dir) for c in R.COINS}
    per_coin = {c: audit_series(c, t, r) for c, (t, r) in series.items()}

    # Equal-weight basket: mean funding rate on the common timestamps
    # in-window ($10k total, 1/3 per coin; APRs identical per-$).
    frames = []
    for c, (t, r) in series.items():
        m = (t >= R.WINDOW_START_MS) & (t < R.WINDOW_END_MS)
        frames.append(pd.Series(r[m], index=t[m], name=c))
    joined = pd.concat(frames, axis=1, join="inner").sort_index()
    basket = audit_series("BASKET_equal_weight", joined.index.to_numpy(),
                          joined.mean(axis=1).to_numpy())
    gate = evaluate_gate(basket)
    return {
        "window": {"start_ms": R.WINDOW_START_MS, "end_ms_exclusive": R.WINDOW_END_MS,
                   "start": _iso(R.WINDOW_START_MS),
                   "end_exclusive": _iso(R.WINDOW_END_MS),
                   "hours": (R.WINDOW_END_MS - R.WINDOW_START_MS) / R.HOUR_MS},
        "cost_model": {
            "round_trip_bp_once": R.ROUND_TRIP_BP,
            "detail": "maker both legs: spot 4.0bp + perp 1.5bp per side, "
                      "entry+exit once for always-on hold",
            "spot_drag_scenarios_apr_pct": list(R.SPOT_DRAG_APR_PCT),
            "notional_usd": R.NOTIONAL_USD,
        },
        "per_coin": per_coin,
        "basket": basket,
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
        "caveats": [
            "Upper bound: realised spot-leg basis PnL unmodelled "
            "(no spot series in cache); basis shocks are scenarios.",
            "Gate APR denominator is $10k notional; total capital "
            "is spot $10k + perp margin, cutting APR on total "
            "capital to ~1/2 at 1x, ~2/3 at 2x (reported).",
            "Maker fills assumed; non-fill/queue/ADL/downtime and "
            "post-window funding regime change unmodelled.",
            "Liquidation buffer ignores maintenance margin "
            "(upper bound) and cross-margin spot offset.",
            "One 271d window with no funding mania and no prolonged "
            "negative-funding regime; not forward evidence.",
        ],
    }
