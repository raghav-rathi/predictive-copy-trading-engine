"""Fee drag decomposition per coin (batch 81).

Batch 69 measured pooled fee share (8.9% of gross wins); this splits
it by coin and by underlying, where notional and trade counts differ.
Diagnostic only. Paper only."""
from __future__ import annotations
import numpy as np
import pandas as pd
from strategies.winner_fee_drag_by_coin import risk as R
__all__ = ["bucket", "analyze", "summary_lines"]

def bucket(df: pd.DataFrame) -> dict:
    n = int(len(df))
    if not n:
        return {"trades": 0, "net_pnl_usd": 0.0, "gross_pnl_usd": 0.0,
                "fees_usd": 0.0, "gross_wins_usd": 0.0,
                "fee_share_gross_wins": None, "fees_per_trade_usd": 0.0,
                "expectancy_usd": 0.0, "win_rate": 0.0}
    gross = df["gross_pnl"].to_numpy(float)
    gross_wins = float(gross[gross > 0].sum())
    fees = float(df["fees_usd"].sum())
    return {"trades": n, "net_pnl_usd": float(df["net_pnl"].sum()),
            "gross_pnl_usd": float(gross.sum()), "fees_usd": fees,
            "gross_wins_usd": gross_wins,
            "fee_share_gross_wins": (fees / gross_wins) if gross_wins > 0 else None,
            "fees_per_trade_usd": fees / n,
            "expectancy_usd": float(df["net_pnl"].mean()),
            "win_rate": float((df["net_pnl"] > 0).mean())}

def analyze(trades: pd.DataFrame) -> dict:
    pooled = bucket(trades)
    by_coin = {c: bucket(trades[trades["coin"] == c]) for c in R.COINS} if len(trades) else {}
    by_slug = {s: bucket(trades[trades["underlying"] == s])
               for s in R.UNDERLYINGS} if len(trades) else {}
    failing = sorted(c for c, b in by_coin.items()
                     if b["fee_share_gross_wins"] is None
                     or b["fee_share_gross_wins"] >= R.GATE_MAX_FEE_SHARE_GROSS_WINS
                     or b["expectancy_usd"] <= 0)
    return {"trades": pooled["trades"], "net_pnl_usd": pooled["net_pnl_usd"],
            "expectancy_usd": pooled["expectancy_usd"],
            "win_rate": pooled["win_rate"], "pooled": pooled,
            "by_coin": by_coin, "by_underlying": by_slug,
            "gate": {"max_fee_share_gross_wins": R.GATE_MAX_FEE_SHARE_GROSS_WINS,
                     "failing_coins": failing,
                     "passes": bool(by_coin and not failing)}}

def summary_lines(a: dict) -> list:
    def fmt(label, b):
        share = b["fee_share_gross_wins"]
        return (f"FEE-DRAG {label} n={b['trades']} fees=${b['fees_usd']:.2f} "
                f"share_gross_wins={'n/a' if share is None else f'{100*share:.1f}%'} "
                f"net=${b['net_pnl_usd']:.2f} exp=${b['expectancy_usd']:.2f}")
    lines = [fmt("pooled", a["pooled"])]
    lines += [fmt(c, b) for c, b in a["by_coin"].items()]
    lines += [fmt(s, b) for s, b in a["by_underlying"].items()]
    return lines
