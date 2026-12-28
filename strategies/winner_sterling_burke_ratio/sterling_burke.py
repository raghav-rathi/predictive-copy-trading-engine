"""Sterling & Burke ratios on the pooled dow+hammer book (batch 79).

Daily equity = $10,000 + cumulative net PnL by exit day (UTC);
days with no closes carried flat; span is first-to-last exit day
inclusive. The $10,000 base is prepended as the day before the
first exit (batch-65 drawdown-anatomy precedent) so an opening
loss registers as drawdown. Annualized return is simple:
(total net / 10,000) / years, years = span_days / 365.25.

Drawdown episodes are non-overlapping peak-to-trough excursions
of the daily equity curve (an episode ends when equity first
regains its peak; a final unrecovered episode is kept). Episode
DD fraction = (peak - trough) / peak.
Sterling = ann. return / mean(largest 3 episode DD fractions)
(all episodes if fewer than 3). Burke = ann. return /
sqrt(sum of squared episode DD fractions). Calmar (ann. return /
max DD fraction) reported for reference. No episodes => ratios
unbounded (None, JSON-safe; gate treats positive-net unbounded
as >= threshold). Diagnostic only; gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_sterling_burke_ratio import risk as R

__all__ = ["daily_equity", "drawdown_episodes", "analyze",
           "summary_lines"]


def daily_equity(trades: pd.DataFrame):
    """(dates, equity) daily curve incl. prepended base point.

    dates are ISO strings; equity[0] is the $10k base dated the
    day before the first exit, then one point per calendar day
    first-to-last exit day, flat on no-close days."""
    if len(trades) == 0:
        return [], np.array([])
    ts = pd.to_datetime(trades["exit_t"].to_numpy(np.int64),
                        unit="ms", utc=True).normalize()
    daily = pd.Series(trades["net_pnl"].to_numpy(float)).groupby(
        ts).sum()
    idx = pd.date_range(daily.index.min(), daily.index.max(),
                        freq="D", tz="UTC")
    daily = daily.reindex(idx, fill_value=0.0)
    equity = R.BASE_EQUITY_USD + np.concatenate(
        [[0.0], np.cumsum(daily.to_numpy(float))])
    dates = [str((idx[0] - pd.Timedelta(days=1)).date())] + \
        [str(d.date()) for d in idx]
    return dates, equity


def drawdown_episodes(dates, equity) -> list:
    """Non-overlapping peak-to-trough episodes of an equity
    curve. Each: peak/trough/recovery dates (recovery None if
    unrecovered), depth_usd, dd_fraction=(peak-trough)/peak."""
    eq = np.asarray(equity, dtype=float)
    out, peak_i, trough_i, in_dd = [], 0, 0, False
    for i in range(1, len(eq)):
        if eq[i] >= eq[peak_i]:
            if in_dd:
                out.append((peak_i, trough_i, i))
                in_dd = False
            peak_i, trough_i = i, i
        else:
            in_dd = True
            if eq[i] < eq[trough_i]:
                trough_i = i
    if in_dd:
        out.append((peak_i, trough_i, None))
    return [{"peak_date": dates[p], "trough_date": dates[t],
             "recovery_date": dates[r] if r is not None else None,
             "peak_equity_usd": float(eq[p]),
             "trough_equity_usd": float(eq[t]),
             "depth_usd": float(eq[p] - eq[t]),
             "dd_fraction": float((eq[p] - eq[t]) / eq[p])
             if eq[p] > 0 else 0.0}
            for p, t, r in out]


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    net = float(x.sum()) if n else 0.0
    dates, equity = daily_equity(trades)
    eps = drawdown_episodes(dates, equity) if n else []
    span_days = max(len(dates) - 1, 0)  # excl. prepended base
    years = span_days / R.DAYS_PER_YEAR if span_days else 0.0
    ann_return = ((net / R.BASE_EQUITY_USD) / years
                  if years > 0 else None)
    fracs = sorted((e["dd_fraction"] for e in eps), reverse=True)
    max_dd_frac = fracs[0] if fracs else 0.0
    top_k = fracs[:R.STERLING_TOP_K]
    sterling_denom = float(np.mean(top_k)) if top_k else 0.0
    burke_denom = (float(math.sqrt(sum(f * f for f in fracs)))
                   if fracs else 0.0)

    def ratio(denom):
        if ann_return is None:
            return None
        return ann_return / denom if denom > 0 else None

    sterling, burke = ratio(sterling_denom), ratio(burke_denom)
    calmar = ratio(max_dd_frac)
    unbounded = bool(n and not eps and net > 0)
    def ok(v, thresh):
        return bool(unbounded
                    or (v is not None and v >= thresh))
    passes = bool(n >= R.GATE_MIN_TRADES
                  and ok(sterling, R.GATE_MIN_STERLING)
                  and ok(burke, R.GATE_MIN_BURKE))
    out = {
        "trades": n,
        "net_pnl_usd": net,
        "expectancy_usd": float(x.mean()) if n else 0.0,
        "win_rate": float((x > 0).mean()) if n else 0.0,
        "base_equity_usd": R.BASE_EQUITY_USD,
        "end_equity_usd": float(equity[-1]) if n else R.BASE_EQUITY_USD,
        "first_exit_day": dates[1] if len(dates) > 1 else None,
        "last_exit_day": dates[-1] if len(dates) > 1 else None,
        "span_days": span_days,
        "years": years,
        "annualized_return": ann_return,
        "n_episodes": len(eps),
        "max_dd_fraction": max_dd_frac,
        "max_dd_pct": 100.0 * max_dd_frac,
        "max_dd_usd": max((e["depth_usd"] for e in eps),
                          default=0.0),
        "sterling_top_k": R.STERLING_TOP_K,
        "sterling_denominator": sterling_denom,
        "burke_denominator": burke_denom,
        "sterling_ratio": sterling,
        "burke_ratio": burke,
        "calmar_ratio": calmar,
        "unbounded": unbounded,
        "episodes": eps,
        "largest_episodes": sorted(
            eps, key=lambda e: -e["dd_fraction"])[:5],
        "gate": {"sterling_ratio": sterling,
                 "burke_ratio": burke,
                 "min_sterling": R.GATE_MIN_STERLING,
                 "min_burke": R.GATE_MIN_BURKE,
                 "unbounded": unbounded,
                 "min_trades": R.GATE_MIN_TRADES,
                 "passes": passes},
    }
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(v, spec=".4f"):
        return "unbounded" if v is None else format(v, spec)
    lines = [
        f"STERLING/BURKE pooled n={a['trades']} "
        f"net=${a['net_pnl_usd']:.2f} span={a['span_days']}d "
        f"({a['years']:.3f}y) ann_return="
        f"{fmt(a['annualized_return'])} "
        f"episodes={a['n_episodes']} maxDD="
        f"{a['max_dd_pct']:.2f}% (${a['max_dd_usd']:.2f})",
        f"  sterling={fmt(a['sterling_ratio'])} "
        f"(denom mean-top{ a['sterling_top_k']}="
        f"{a['sterling_denominator']:.4f}) "
        f"burke={fmt(a['burke_ratio'])} "
        f"(denom={a['burke_denominator']:.4f}) "
        f"calmar={fmt(a['calmar_ratio'])}",
    ]
    for e in a["largest_episodes"][:3]:
        lines.append(
            f"  EPISODE {e['peak_date']}->{e['trough_date']} "
            f"dd={100 * e['dd_fraction']:.2f}% "
            f"(${e['depth_usd']:.2f}) recovery="
            f"{e['recovery_date']}")
    return lines
