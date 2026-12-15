"""Fixed take-profit overlay on the pooled winners (batch 66).

Batch 64: 70.2% of losers were once +50bp (MFE). This walks each
closed trade's bars from entry; if favourable excursion first
reaches the TP threshold on a bar strictly before the original
exit bar, the trade exits at the TP price instead. TP first
touched on the exit bar itself = NOT filled (intrabar ordering
vs the original exit is unobservable; conservative). Fees kept
as originally charged (stated approximation). Trade count never
changes. Gate pre-registered in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_coin_split.coin_split import trade_metrics
from strategies.winner_take_profit_overlay import risk as R

__all__ = ["apply_overlay", "analyze", "summary_lines"]

_TRADE_COLS = ("underlying", "coin", "side", "entry_t", "exit_t",
               "exit_reason", "entry_px", "qty", "gross_pnl",
               "net_pnl", "fees_usd")


def _tp_fill_bar(trade, bars: pd.DataFrame, tp_bp: float):
    """Index (into bars) of first pre-exit bar reaching TP, or None."""
    t = bars["t"].to_numpy()
    lo = int(np.searchsorted(t, int(trade["entry_t"]), side="left"))
    hi = int(np.searchsorted(t, int(trade["exit_t"]), side="left"))
    if lo >= hi:
        return None  # entry bar == exit bar: no pre-exit bar exists
    entry = float(trade["entry_px"])
    seg = bars.iloc[lo:hi]  # entry bar .. bar before exit bar
    if trade["side"] == "long":
        fav_bp = (seg["h"].to_numpy(float) / entry - 1.0) * 1e4
    elif trade["side"] == "short":
        fav_bp = (1.0 - seg["l"].to_numpy(float) / entry) * 1e4
    else:
        raise ValueError(f"unknown side {trade['side']!r}")
    hits = np.flatnonzero(fav_bp >= tp_bp)
    return lo + int(hits[0]) if len(hits) else None


def apply_overlay(trades: pd.DataFrame, bars_by_coin: dict,
                  tp_bp: float) -> pd.DataFrame:
    """Copy of trades with TP exits substituted where filled."""
    for col in _TRADE_COLS:
        if col not in trades.columns:
            raise ValueError(f"trades missing column {col!r}")
    out = trades.copy().reset_index(drop=True)
    out["tp_filled"] = False
    out["orig_net_pnl"] = out["net_pnl"].astype(float)
    for i, tr in out.iterrows():
        bars = bars_by_coin[tr["coin"]]
        fill_i = _tp_fill_bar(tr, bars, tp_bp)
        if fill_i is None:
            continue
        notional = float(tr["entry_px"]) * float(tr["qty"])
        gross = tp_bp / 1e4 * notional
        out.at[i, "gross_pnl"] = gross
        out.at[i, "net_pnl"] = gross - float(tr["fees_usd"])
        out.at[i, "exit_t"] = int(bars["t"].iloc[fill_i])
        out.at[i, "exit_reason"] = "take_profit"
        out.at[i, "tp_filled"] = True
    return out


def _cell(trades: pd.DataFrame, bars_by_coin: dict, tp_bp) -> dict:
    if tp_bp is None:
        m = trade_metrics(trades)
        return {"tp_bp": None, **m, "trades_altered": 0,
                "winners_truncated": 0, "losers_rescued": 0,
                "losers_improved_still_red": 0,
                "delta_net_usd": 0.0}
    ov = apply_overlay(trades, bars_by_coin, tp_bp)
    filled = ov[ov["tp_filled"]]
    m = trade_metrics(ov)
    return {
        "tp_bp": float(tp_bp), **m,
        "trades_altered": int(len(filled)),
        "winners_truncated": int(((filled["orig_net_pnl"] > 0)
                                  & (filled["net_pnl"]
                                     < filled["orig_net_pnl"])).sum()),
        "losers_rescued": int(((filled["orig_net_pnl"] <= 0)
                               & (filled["net_pnl"] > 0)).sum()),
        "losers_improved_still_red": int(
            ((filled["orig_net_pnl"] <= 0) & (filled["net_pnl"] <= 0)
             & (filled["net_pnl"] > filled["orig_net_pnl"])).sum()),
        "delta_net_usd": float(ov["net_pnl"].sum()
                               - trades["net_pnl"].sum()),
    }


def analyze(trades: pd.DataFrame, bars_by_coin: dict) -> dict:
    if len(trades) == 0:
        return {"gate": {"passes": False, "reason": "no trades"}}
    baseline = _cell(trades, bars_by_coin, None)
    cells = [_cell(trades, bars_by_coin, tp)
             for tp in R.TP_THRESHOLDS_BP]
    best = max(cells, key=lambda c: c["net_pnl_usd"])
    net_needed = baseline["net_pnl_usd"] * (
        1.0 + R.GATE_MIN_NET_IMPROVEMENT_FRAC)
    gate = {
        "baseline_net_usd": baseline["net_pnl_usd"],
        "baseline_pf": baseline["profit_factor"],
        "best_tp_bp": best["tp_bp"],
        "best_net_usd": best["net_pnl_usd"],
        "min_net_usd": float(net_needed),
        "best_pf": best["profit_factor"],
        "min_pf": baseline["profit_factor"] + R.GATE_MIN_PF_IMPROVEMENT,
        "best_trades_altered": best["trades_altered"],
        "min_trades_altered": R.GATE_MIN_TRADES_ALTERED,
        "passes": bool(best["net_pnl_usd"] >= net_needed
                       and best["profit_factor"]
                       >= baseline["profit_factor"]
                       + R.GATE_MIN_PF_IMPROVEMENT
                       and best["trades_altered"]
                       >= R.GATE_MIN_TRADES_ALTERED),
    }
    return {"baseline": baseline, "cells": cells, "gate": gate}


def summary_lines(a: dict) -> list:
    b = a["baseline"]
    lines = [f"BASELINE net=${b['net_pnl_usd']:.2f} "
             f"PF={b['profit_factor']:.2f} "
             f"exp=${b['expectancy_usd']:.2f} "
             f"win%={100 * b['win_rate']:.1f} trades={b['trades']}"]
    for c in a["cells"]:
        lines.append(
            f"TP {c['tp_bp']:.0f}bp net=${c['net_pnl_usd']:.2f} "
            f"(delta ${c['delta_net_usd']:+.2f}) "
            f"PF={c['profit_factor']:.2f} "
            f"exp=${c['expectancy_usd']:.2f} "
            f"win%={100 * c['win_rate']:.1f} "
            f"altered={c['trades_altered']} "
            f"winners_truncated={c['winners_truncated']} "
            f"losers_rescued={c['losers_rescued']} "
            f"losers_improved_still_red="
            f"{c['losers_improved_still_red']}")
    return lines
