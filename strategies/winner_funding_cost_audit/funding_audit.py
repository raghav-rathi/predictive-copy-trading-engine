"""Realized funding during winner holds (batch 66).

Audits the use_funding=False assumption: per trade, funding PnL
= -(sum of hourly funding_rate over [entry_t, exit_t)) x notional
for longs, + for shorts (longs pay when funding > 0; same sign
convention as strategies/backtest.funding_pnl_usd). Notional =
entry_px x qty, both recorded by the harness. Funding frames are
bound to the backtest window by the runner. Gate pre-registered
in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_coin_split.coin_split import profit_factor
from strategies.winner_funding_cost_audit import risk as R

__all__ = ["analyze", "summary_lines", "audit_trades"]

HOUR_MS = 3_600_000


def audit_trades(trades: pd.DataFrame, funding: dict) -> pd.DataFrame:
    """Add notional_usd, funding_usd, funding_bp, coverage cols."""
    tr = trades.copy().reset_index(drop=True)
    series = {}
    for coin, df in funding.items():
        d = df.drop_duplicates("t", keep="first").sort_values("t")
        series[coin] = (d["t"].to_numpy(np.int64),
                        d["funding_rate"].to_numpy(float),
                        np.concatenate([[0.0],
                                        np.cumsum(d["funding_rate"]
                                                  .to_numpy(float))]))
    notionals, fund_usd, found, expected = [], [], [], []
    for row in tr.itertuples():
        notional = float(row.entry_px) * float(row.qty)
        notionals.append(notional)
        exp_h = int(round((int(row.exit_t) - int(row.entry_t)) / HOUR_MS))
        expected.append(exp_h)
        ts, _rates, csum = series.get(row.coin, (np.array([], np.int64),
                                                 None, np.array([0.0])))
        lo = int(np.searchsorted(ts, int(row.entry_t), side="left"))
        hi = int(np.searchsorted(ts, int(row.exit_t), side="left"))
        found.append(hi - lo)
        rate_sum = float(csum[hi] - csum[lo])
        fund_usd.append(-rate_sum * notional if row.side == "long"
                        else rate_sum * notional)
    tr["notional_usd"] = notionals
    tr["funding_usd"] = fund_usd
    tr["funding_bp"] = np.where(
        tr["notional_usd"] > 0,
        tr["funding_usd"] / tr["notional_usd"] * 1e4, 0.0)
    tr["funding_bars_found"] = found
    tr["funding_bars_expected"] = expected
    tr["full_coverage"] = tr["funding_bars_found"] >= tr["funding_bars_expected"]
    return tr


def _split(tr: pd.DataFrame, col: str) -> dict:
    out = {}
    for key, g in tr.groupby(col):
        out[str(key)] = {
            "trades": int(len(g)),
            "funding_usd": float(g["funding_usd"].sum()),
            "mean_bp_per_trade": float(g["funding_bp"].mean()),
            "gross_pnl_usd": float(g["gross_pnl"].sum()),
            "net_pnl_usd": float(g["net_pnl"].sum()),
        }
    return out


def analyze(trades: pd.DataFrame, funding: dict) -> dict:
    if len(trades) == 0:
        return {"gate": {"passes": False, "reason": "no trades"}}
    tr = audit_trades(trades, funding)
    total_funding = float(tr["funding_usd"].sum())
    gross = float(tr["gross_pnl"].sum())
    net = float(tr["net_pnl"].sum())
    mean_bp = float(tr["funding_bp"].mean())
    pct_gross = 100.0 * total_funding / gross if gross != 0 else float("inf")
    adjusted = tr["net_pnl"].to_numpy(float) + tr["funding_usd"].to_numpy(float)
    worst = tr.nsmallest(5, "funding_usd")
    gate = {
        "net_funding_usd": total_funding,
        "funding_pct_of_gross": pct_gross,
        "max_abs_pct_of_gross": R.GATE_MAX_FUNDING_PCT_OF_GROSS,
        "mean_bp_per_trade": mean_bp,
        "max_abs_mean_bp_per_trade": R.GATE_MAX_MEAN_BP_PER_TRADE,
        "passes": bool(abs(pct_gross) < R.GATE_MAX_FUNDING_PCT_OF_GROSS
                       and abs(mean_bp) < R.GATE_MAX_MEAN_BP_PER_TRADE),
    }
    return {
        "trades": int(len(tr)),
        "coverage": {
            "full_coverage_trades": int(tr["full_coverage"].sum()),
            "total_trades": int(len(tr)),
            "bars_found": int(tr["funding_bars_found"].sum()),
            "bars_expected": int(tr["funding_bars_expected"].sum()),
        },
        "net_funding_usd": total_funding,
        "funding_paid_usd": float(-tr.loc[tr["funding_usd"] < 0,
                                           "funding_usd"].sum()),
        "funding_received_usd": float(tr.loc[tr["funding_usd"] > 0,
                                              "funding_usd"].sum()),
        "mean_bp_per_trade": mean_bp,
        "notional_weighted_bp": float(
            total_funding / tr["notional_usd"].sum() * 1e4)
        if tr["notional_usd"].sum() > 0 else 0.0,
        "gross_pnl_usd": gross,
        "net_pnl_usd": net,
        "funding_pct_of_gross": pct_gross,
        "funding_adjusted_net_usd": float(adjusted.sum()),
        "funding_adjusted_pf": profit_factor(adjusted),
        "by_underlying": _split(tr, "underlying"),
        "by_coin": _split(tr, "coin"),
        "by_side": _split(tr, "side"),
        "worst_trades": [
            {"underlying": r.underlying, "coin": r.coin, "side": r.side,
             "entry_t": int(r.entry_t), "exit_t": int(r.exit_t),
             "notional_usd": float(r.notional_usd),
             "funding_usd": float(r.funding_usd),
             "funding_bp": float(r.funding_bp),
             "net_pnl_usd": float(r.net_pnl)}
            for r in worst.itertuples()],
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    cov = a["coverage"]
    lines = [
        f"FUNDING net=${a['net_funding_usd']:.2f} "
        f"(paid=${a['funding_paid_usd']:.2f} "
        f"received=${a['funding_received_usd']:.2f}) "
        f"mean={a['mean_bp_per_trade']:.3f}bp/trade "
        f"notional-wtd={a['notional_weighted_bp']:.3f}bp "
        f"={a['funding_pct_of_gross']:.2f}% of gross "
        f"adj_net=${a['funding_adjusted_net_usd']:.2f} "
        f"adj_PF={a['funding_adjusted_pf']:.2f} "
        f"coverage={cov['full_coverage_trades']}/{cov['total_trades']} trades "
        f"({cov['bars_found']}/{cov['bars_expected']} bars)"]
    for name in ("by_underlying", "by_coin", "by_side"):
        for key, s in a[name].items():
            lines.append(f"FUNDING {name} {key}: trades={s['trades']} "
                         f"funding=${s['funding_usd']:.2f} "
                         f"mean={s['mean_bp_per_trade']:.3f}bp/trade")
    for w in a["worst_trades"][:3]:
        lines.append(f"WORST {w['underlying']} {w['coin']} {w['side']} "
                     f"funding=${w['funding_usd']:.2f} "
                     f"({w['funding_bp']:.2f}bp) net=${w['net_pnl_usd']:.2f}")
    return lines
