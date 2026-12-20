"""Per-coin realised-equity drawdown anatomy (batch 71).

Exit-event equity per coin (dow+hammer pooled within coin) and
pooled. Realised only: intra-trade MTM drawdown is deeper.
Diagnostic only. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_coin_drawdown import risk as R

__all__ = ["analyze", "summary_lines", "drawdown_stats"]


def drawdown_stats(trades: pd.DataFrame, capital_usd: float) -> dict:
    g = (trades.sort_values("exit_t").reset_index(drop=True)
         if "exit_t" in trades.columns else trades.iloc[0:0])
    n = int(len(g))
    net = float(g["net_pnl"].sum()) if n else 0.0
    wins = float(g.loc[g["net_pnl"] > 0, "net_pnl"].sum()) if n else 0.0
    losses = float(-g.loc[g["net_pnl"] < 0, "net_pnl"].sum()) if n else 0.0
    base = {"trades": n, "net_pnl_usd": net,
            "gross_pnl_usd": float(g["gross_pnl"].sum()) if n else 0.0,
            "fees_usd": float(g["fees_usd"].sum()) if n else 0.0,
            "expectancy_usd": net / n if n else 0.0,
            "win_rate": float((g["net_pnl"] > 0).mean()) if n else 0.0,
            "profit_factor": wins / losses if losses else float("inf") if wins else 0.0,
            "capital_usd": float(capital_usd)}
    if not n:
        return {**base, "max_dd_usd": 0.0, "max_dd_pct_of_capital": 0.0,
                "max_dd_to_net": float("inf"), "recovery_factor": 0.0,
                "underwater_share_of_exits": 0.0,
                "longest_underwater_days": 0.0,
                "peak_exit_t": None, "trough_exit_t": None,
                "recovered": True}
    eq = np.concatenate([[0.0], np.cumsum(g["net_pnl"].to_numpy(float))])
    times = np.concatenate([[int(g["exit_t"].iloc[0])],
                            g["exit_t"].to_numpy(np.int64)])
    peak = np.maximum.accumulate(eq)
    dd = peak - eq
    trough_i = int(np.argmax(dd))
    peak_i = int(np.argmax(eq[:trough_i + 1])) if trough_i else 0
    max_dd = float(dd[trough_i])
    # Longest underwater stretch: from a peak exit time until the
    # first later exit back at/above that peak (or last exit).
    longest_ms, uw_start, uw_peak = 0, None, None
    for i in range(len(eq)):
        if eq[i] >= peak[i]:
            if uw_start is not None:
                longest_ms = max(longest_ms, int(times[i] - uw_start))
                uw_start = None
        elif uw_start is None:
            uw_start = int(times[i - 1]) if i else int(times[0])
    if uw_start is not None:
        longest_ms = max(longest_ms, int(times[-1] - uw_start))
    return {**base,
            "max_dd_usd": max_dd,
            "max_dd_pct_of_capital": 100.0 * max_dd / capital_usd if capital_usd else 0.0,
            "max_dd_to_net": max_dd / net if net > 0 else float("inf"),
            "recovery_factor": net / max_dd if max_dd else float("inf"),
            "underwater_share_of_exits": float(np.mean(dd[1:] > 0)),
            "longest_underwater_days": longest_ms / 86_400_000.0,
            "peak_exit_t": int(times[peak_i]),
            "trough_exit_t": int(times[trough_i]),
            "peak_equity_usd": float(eq[peak_i]),
            "trough_equity_usd": float(eq[trough_i]),
            "end_equity_usd": float(eq[-1]),
            # Max-DD episode recovered iff equity later regains
            # the peak that preceded the trough.
            "recovered": bool(max_dd == 0
                              or eq[trough_i:].max() >= eq[peak_i])}


def analyze(trades: pd.DataFrame) -> dict:
    out = {"trades": int(len(trades)),
           "pooled": drawdown_stats(trades, 3 * R.COIN_CAPITAL_USD),
           "by_coin": {}}
    for coin in R.COINS:
        g = trades[trades["coin"] == coin] if "coin" in trades.columns \
            else trades.iloc[0:0]
        out["by_coin"][coin] = drawdown_stats(g, R.COIN_CAPITAL_USD)
    worst = max(out["by_coin"].items(),
                key=lambda kv: kv[1]["max_dd_to_net"], default=(None, {}))
    gate = {"worst_coin": worst[0],
            "worst_max_dd_to_net": worst[1].get("max_dd_to_net"),
            "max_dd_to_net_gate": R.GATE_MAX_DD_TO_NET,
            "per_coin_net_usd": {c: s["net_pnl_usd"]
                                 for c, s in out["by_coin"].items()},
            "passes": bool(all(s["trades"] > 0 and s["net_pnl_usd"] > 0
                               and s["max_dd_to_net"] <= R.GATE_MAX_DD_TO_NET
                               for s in out["by_coin"].values()))}
    if not len(trades):
        gate["reason"] = "no trades"
    out["gate"] = gate
    return out


def summary_lines(a: dict) -> list:
    lines = []
    for name, s in [("POOLED", a["pooled"]), *a["by_coin"].items()]:
        lines.append(
            f"DD {name} trades={s['trades']} net=${s['net_pnl_usd']:.2f} "
            f"maxDD=${s['max_dd_usd']:.2f} ({s['max_dd_pct_of_capital']:.2f}% cap, "
            f"{s['max_dd_to_net']:.2f}x net) recovery={s['recovery_factor']:.2f} "
            f"underwater={100*s['underwater_share_of_exits']:.1f}% of exits "
            f"longest_uw={s['longest_underwater_days']:.1f}d PF={s['profit_factor']:.2f}")
    return lines
