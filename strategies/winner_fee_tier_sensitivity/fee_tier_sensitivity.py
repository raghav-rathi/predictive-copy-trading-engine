"""Fee-tier sensitivity of the pooled winner book (batch 76).

Fees killed the 1h TA program (~11bp taker RT vs ~1-3bp gross
edge); batch 63 put the pooled dow+hammer cost breakeven at
47.47bp. This diagnostic sweeps round-trip cost tiers (3bp
maker naive, 9bp haircut base, 11bp taker, 15/20/30bp stress)
over the pooled closed trades, adjusting each trade from the
9bp base by per-trade notional (qty * entry_px):
net(tier) = net_pnl - (tier_bp - 9)/10000 * notional.
Reports pooled net / PF / expectancy per tier and the breakeven
bp where net = 0. Diagnostic only; gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_fee_tier_sensitivity import risk as R

__all__ = ["analyze", "summary_lines", "tier_pnls", "tier_stats",
           "breakeven_bp"]


def tier_pnls(net: np.ndarray, notional: np.ndarray, tier_bp: float,
              base_bp: float = R.BASE_BP) -> np.ndarray:
    """Per-trade net PnL repriced from base_bp to tier_bp RT cost."""
    return (np.asarray(net, dtype=float)
            - (tier_bp - base_bp) / 10_000.0
            * np.asarray(notional, dtype=float))


def tier_stats(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    wins = float(x[x > 0].sum()) if n else 0.0
    losses = float(-x[x < 0].sum()) if n else 0.0
    return {"trades": n,
            "net_pnl_usd": float(x.sum()) if n else 0.0,
            "expectancy_usd": float(x.mean()) if n else 0.0,
            "win_rate": float((x > 0).mean()) if n else 0.0,
            "profit_factor": (wins / losses) if losses > 0 else None}


def breakeven_bp(net: np.ndarray, notional: np.ndarray,
                 base_bp: float = R.BASE_BP):
    """RT bp where pooled net = 0; None if no notional traded."""
    total_notional = float(np.asarray(notional, dtype=float).sum())
    if total_notional <= 0:
        return None
    return base_bp + 10_000.0 * float(np.asarray(net, dtype=float).sum()) \
        / total_notional


def _sweep(net: np.ndarray, notional: np.ndarray) -> dict:
    return {str(t): tier_stats(tier_pnls(net, notional, t))
            for t in R.FEE_TIERS_BP}


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    if n:
        net = trades["net_pnl"].to_numpy(float)
        notional = (trades["qty"].to_numpy(float)
                    * trades["entry_px"].to_numpy(float))
        fees = trades["fees_usd"].to_numpy(float) \
            if "fees_usd" in trades.columns else np.zeros(n)
    else:
        net = notional = fees = np.array([])
    total_notional = float(notional.sum()) if n else 0.0
    tiers = _sweep(net, notional)
    gate_net = tiers[str(R.GATE_TIER_BP)]["net_pnl_usd"]
    passes = bool(n >= R.GATE_MIN_TRADES and gate_net > 0)
    out = {"trades": n,
           "total_net_pnl_usd": float(net.sum()) if n else 0.0,
           "total_notional_usd": total_notional,
           "total_fees_usd": float(fees.sum()) if n else 0.0,
           # Actual modelled fees vs entry notional (fees also
           # touch exit notional, so this need not equal 9bp).
           "implied_base_fee_bp": (10_000.0 * float(fees.sum())
                                   / total_notional)
           if total_notional > 0 else None,
           "base_bp": R.BASE_BP,
           "tiers_bp": tiers,
           "breakeven_bp": breakeven_bp(net, notional),
           "by_underlying": {}}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            g_net = g["net_pnl"].to_numpy(float)
            g_notional = (g["qty"].to_numpy(float)
                          * g["entry_px"].to_numpy(float))
            out["by_underlying"][str(slug)] = {
                "tiers_bp": _sweep(g_net, g_notional),
                "breakeven_bp": breakeven_bp(g_net, g_notional)}
    out["gate"] = {"gate_tier_bp": R.GATE_TIER_BP,
                   "net_at_gate_tier_usd": gate_net,
                   "breakeven_bp": out["breakeven_bp"],
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, tiers, be):
        parts = []
        for t in R.FEE_TIERS_BP:
            b = tiers[str(t)]
            pf = "None" if b["profit_factor"] is None \
                else f"{b['profit_factor']:.2f}"
            parts.append(f"{t}bp net=${b['net_pnl_usd']:.2f} "
                         f"exp=${b['expectancy_usd']:.2f} PF={pf}")
        be_s = "None" if be is None else f"{be:.2f}bp"
        return f"FEE {name} breakeven={be_s} | " + " | ".join(parts)
    lines = [fmt("pooled", a["tiers_bp"], a["breakeven_bp"])]
    for slug in sorted(a["by_underlying"]):
        u = a["by_underlying"][slug]
        lines.append(fmt(slug, u["tiers_bp"], u["breakeven_bp"]))
    imp = a["implied_base_fee_bp"]
    lines.append("FEE implied_base_fee_bp="
                 + ("None" if imp is None else f"{imp:.2f}")
                 + f" total_notional=${a['total_notional_usd']:.2f}")
    return lines
