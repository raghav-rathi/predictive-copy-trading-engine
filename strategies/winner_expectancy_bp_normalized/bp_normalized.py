"""Per-trade expectancy in bp of entry notional (batch 81).

Dollar expectancy mixes position sizes; bp of entry notional
(qty*entry_px) is the unit the ledger cost hurdle (>15bp/trade at
taker costs) is stated in. Pooled + per coin + per underlying.
Diagnostic only. Paper only."""
from __future__ import annotations
import numpy as np
import pandas as pd
from strategies.winner_expectancy_bp_normalized import risk as R
__all__ = ["trade_bp", "bucket", "analyze", "summary_lines"]

def trade_bp(trades: pd.DataFrame) -> pd.DataFrame:
    out = trades.copy()
    notional = out["qty"].to_numpy(float) * out["entry_px"].to_numpy(float)
    out["notional_usd"] = notional
    for col in ("net_pnl", "gross_pnl", "fees_usd"):
        out[col + "_bp"] = np.where(notional > 0,
                                    1e4 * out[col].to_numpy(float) / notional, np.nan)
    return out

def bucket(df: pd.DataFrame) -> dict:
    n = int(len(df))
    if not n:
        return {"trades": 0, "net_bp_mean": 0.0, "net_bp_median": 0.0,
                "gross_bp_mean": 0.0, "fees_bp_mean": 0.0,
                "net_pnl_usd": 0.0, "expectancy_usd": 0.0, "win_rate": 0.0,
                "mean_notional_usd": 0.0}
    return {"trades": n,
            "net_bp_mean": float(df["net_pnl_bp"].mean()),
            "net_bp_median": float(df["net_pnl_bp"].median()),
            "gross_bp_mean": float(df["gross_pnl_bp"].mean()),
            "fees_bp_mean": float(df["fees_usd_bp"].mean()),
            "net_pnl_usd": float(df["net_pnl"].sum()),
            "expectancy_usd": float(df["net_pnl"].mean()),
            "win_rate": float((df["net_pnl"] > 0).mean()),
            "mean_notional_usd": float(df["notional_usd"].mean())}

def analyze(trades: pd.DataFrame) -> dict:
    df = trade_bp(trades) if len(trades) else trades
    pooled = bucket(df) if len(df) else bucket(df.assign(
        net_pnl_bp=[], gross_pnl_bp=[], fees_usd_bp=[], notional_usd=[]))
    by_coin = {c: bucket(df[df["coin"] == c]) for c in R.COINS} if len(df) else {}
    by_slug = {s: bucket(df[df["underlying"] == s])
               for s in R.UNDERLYINGS} if len(df) else {}
    failing = sorted(c for c, b in by_coin.items() if b["net_bp_mean"] <= 0)
    passes = bool(pooled["net_bp_mean"] >= R.GATE_MIN_NET_BP and not failing)
    return {"trades": pooled["trades"], "net_pnl_usd": pooled["net_pnl_usd"],
            "expectancy_usd": pooled["expectancy_usd"],
            "win_rate": pooled["win_rate"], "pooled": pooled,
            "by_coin": by_coin, "by_underlying": by_slug,
            "gate": {"min_net_bp": R.GATE_MIN_NET_BP,
                     "failing_coins": failing, "passes": passes}}

def summary_lines(a: dict) -> list:
    p = a["pooled"]
    lines = [f"BP pooled n={p['trades']} net_bp={p['net_bp_mean']:.2f} "
             f"median_bp={p['net_bp_median']:.2f} gross_bp={p['gross_bp_mean']:.2f} "
             f"fees_bp={p['fees_bp_mean']:.2f}"]
    for c, b in a["by_coin"].items():
        lines.append(f"BP {c} n={b['trades']} net_bp={b['net_bp_mean']:.2f} "
                     f"net=${b['net_pnl_usd']:.2f}")
    for s, b in a["by_underlying"].items():
        lines.append(f"BP {s} n={b['trades']} net_bp={b['net_bp_mean']:.2f} "
                     f"net=${b['net_pnl_usd']:.2f}")
    return lines
