"""Per-coin concentration of always-on funding carry (batch 66).

carry_deployment methodology: collect hourly funding on a
short-perp/long-spot book, 11bp maker round trip once, spot-drag
scenarios. Per coin: gross/net APR, income share, negative-
funding share. Leave-one-coin-out equal-weight baskets on common
timestamps. Funding bound to [START_MS, END_MS) regardless of
cache extent. Upper bound (spot basis unmodelled). Gate
pre-registered in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from strategies.carry_coin_concentration import risk as R

REPO_ROOT = Path(__file__).resolve().parents[2]
FUNDING_DIR = REPO_ROOT / "data" / "funding"

__all__ = ["analyze", "summary_lines", "audit_series", "load_funding",
           "run_audit"]


def _iso(t_ms: int) -> str:
    return datetime.fromtimestamp(
        t_ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def audit_series(label: str, t_ms, rates,
                 window_start_ms: int = R.WINDOW_START_MS,
                 window_end_ms: int = R.WINDOW_END_MS,
                 notional: float = R.NOTIONAL_USD) -> dict:
    """Always-on carry accounting for one hourly funding series."""
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    m = (t >= window_start_ms) & (t < window_end_ms)
    t, r = t[m], r[m]
    window_hours = (window_end_ms - window_start_ms) / R.HOUR_MS
    years = window_hours / R.HOURS_PER_YEAR
    gross_usd = float(notional * r.sum())
    rt_cost = notional * R.ROUND_TRIP_BP / 10_000.0
    scenarios = {}
    for drag in R.SPOT_DRAG_APR_PCT:
        net_usd = gross_usd - rt_cost - notional * drag / 100.0 * years
        scenarios[f"drag_{drag:g}pct"] = {
            "spot_drag_apr_pct": drag,
            "net_usd": net_usd,
            "net_apr_pct": net_usd / notional / years * 100.0 if years else 0.0,
        }
    return {
        "label": label,
        "hours_in_window": int(len(r)),
        "window_hours": window_hours,
        "coverage_share": len(r) / window_hours if window_hours else 0.0,
        "gross_funding_usd": gross_usd,
        "gross_apr_pct": gross_usd / notional / years * 100.0 if years else 0.0,
        "round_trip_cost_usd": rt_cost,
        "scenarios": scenarios,
        "negative_hours": int((r < 0).sum()),
        "negative_share": float((r < 0).mean()) if len(r) else 0.0,
        "positive_share": float((r > 0).mean()) if len(r) else 0.0,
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
    """series: {coin: (t_ms array, funding_rate array)}."""
    per_coin = {c: audit_series(c, *series[c]) for c in R.COINS}
    total_gross = sum(m["gross_funding_usd"] for m in per_coin.values())
    for m in per_coin.values():
        m["income_share"] = (m["gross_funding_usd"] / total_gross
                             if total_gross > 0 else None)
    basket = _basket(series, R.COINS)
    loco = {f"excl_{c}": _basket(series, [x for x in R.COINS if x != c])
            for c in R.COINS}
    gate_key = f"drag_{R.GATE_SPOT_DRAG_APR_PCT:g}pct"
    loco_aprs = {k: v["scenarios"][gate_key]["net_apr_pct"]
                 for k, v in loco.items()}
    max_share = max((m["income_share"] or 0.0) for m in per_coin.values())
    gate = {
        "loco_net_apr_after_2pct_drag": loco_aprs,
        "all_loco_positive": bool(loco_aprs
                                  and all(v > 0 for v in loco_aprs.values())),
        "max_income_share": float(max_share),
        "max_allowed_income_share": R.GATE_MAX_INCOME_SHARE,
        "concentration_ok": bool(total_gross > 0
                                 and max_share <= R.GATE_MAX_INCOME_SHARE),
    }
    gate["passes"] = bool(gate["all_loco_positive"]
                          and gate["concentration_ok"])
    return {
        "window": {"start_ms": R.WINDOW_START_MS,
                   "end_ms_exclusive": R.WINDOW_END_MS,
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
        "leave_one_coin_out": loco,
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
        "caveats": [
            "Upper bound: realised spot-leg basis PnL unmodelled "
            "(no spot series in cache).",
            "APR on $10k notional; total capital is spot + perp "
            "margin, cutting APR on total capital (~1/2 at 1x).",
            "Maker fills assumed; non-fill/ADL/downtime and "
            "post-window funding regime change unmodelled.",
            "One window, one regime; not forward evidence.",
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
    s = a["scenarios"]
    share = a.get("income_share")
    return (f"{a['label']}: hours={a['hours_in_window']} "
            f"gross=${a['gross_funding_usd']:.2f} "
            f"grossAPR={a['gross_apr_pct']:.2f}% "
            f"netAPR drag2={s['drag_2pct']['net_apr_pct']:.2f}% "
            f"drag5={s['drag_5pct']['net_apr_pct']:.2f}% "
            f"negShare={a['negative_share']:.3f}"
            + (f" incomeShare={share:.3f}" if share is not None else ""))


def summary_lines(a: dict) -> list:
    lines = [_row(a["per_coin"][c]) for c in R.COINS]
    lines.append(_row(a["basket"]))
    lines += [f"LOCO {_row(v)}" for v in a["leave_one_coin_out"].values()]
    return lines
