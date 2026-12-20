"""Win-rate stability of the pooled winner book (batch 71).

Rolling 60-trade win rate (step 10, exit-time order), equal-count
chronological quarters, per-coin / per-underlying, vs breakeven
win rate avg_loss/(avg_win+avg_loss). Diagnostic only.
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_win_rate_stability import risk as R

__all__ = ["analyze", "summary_lines", "breakeven_win_rate", "rolling_win_rates"]


def breakeven_win_rate(x: np.ndarray) -> dict:
    wins, losses = x[x > 0], x[x < 0]
    avg_win = float(wins.mean()) if len(wins) else 0.0
    avg_loss = float(-losses.mean()) if len(losses) else 0.0
    be = avg_loss / (avg_win + avg_loss) if (avg_win + avg_loss) else 0.0
    return {"avg_win_usd": avg_win, "avg_loss_usd": avg_loss,
            "payoff_ratio": avg_win / avg_loss if avg_loss else 0.0,
            "breakeven_win_rate": be}


def rolling_win_rates(x: np.ndarray, window: int = R.ROLLING_WINDOW,
                      step: int = R.ROLLING_STEP) -> list:
    if len(x) < window:
        return []
    return [{"start_idx": i, "end_idx": i + window - 1,
             "win_rate": float((x[i:i + window] > 0).mean()),
             "net_pnl_usd": float(x[i:i + window].sum())}
            for i in range(0, len(x) - window + 1, step)]


def _slice_stats(x: np.ndarray) -> dict:
    return {"trades": int(len(x)),
            "win_rate": float((x > 0).mean()) if len(x) else 0.0,
            "net_pnl_usd": float(x.sum()) if len(x) else 0.0,
            **breakeven_win_rate(x)}


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades):
        cols = [c for c in ("exit_t", "entry_t", "underlying", "coin")
                if c in trades.columns]
        t = trades.sort_values(cols).reset_index(drop=True) if cols else trades
    else:
        t = trades
    x = t["net_pnl"].to_numpy(float) if len(t) else np.array([])
    overall = _slice_stats(x)
    roll = rolling_win_rates(x)
    wrs = np.array([r["win_rate"] for r in roll]) if roll else np.array([])
    be = overall["breakeven_win_rate"]
    worst = min(roll, key=lambda r: r["win_rate"]) if roll else None
    out = {"trades": int(len(t)), "overall": overall,
           "rolling": {"window": R.ROLLING_WINDOW, "step": R.ROLLING_STEP,
                       "n_windows": len(roll),
                       "min_win_rate": float(wrs.min()) if len(wrs) else 0.0,
                       "median_win_rate": float(np.median(wrs)) if len(wrs) else 0.0,
                       "max_win_rate": float(wrs.max()) if len(wrs) else 0.0,
                       "first_win_rate": roll[0]["win_rate"] if roll else 0.0,
                       "last_win_rate": roll[-1]["win_rate"] if roll else 0.0,
                       "frac_below_breakeven":
                           float((wrs < be).mean()) if len(wrs) else 0.0,
                       "frac_below_overall":
                           float((wrs < overall["win_rate"]).mean()) if len(wrs) else 0.0,
                       "worst_window": worst, "windows": roll},
           "quarters": [], "by_coin": {}, "by_underlying": {}}
    if len(x):
        for qi, idx in enumerate(np.array_split(np.arange(len(x)), 4)):
            q = _slice_stats(x[idx])
            q.update({"quarter": qi + 1, "start_idx": int(idx[0]),
                      "end_idx": int(idx[-1])})
            if "exit_t" in t.columns:
                q["start_exit_t"] = int(t["exit_t"].iloc[idx[0]])
                q["end_exit_t"] = int(t["exit_t"].iloc[idx[-1]])
            out["quarters"].append(q)
    for col, key in (("coin", "by_coin"), ("underlying", "by_underlying")):
        if len(t) and col in t.columns:
            for name, g in t.groupby(col, sort=True):
                out[key][str(name)] = _slice_stats(g["net_pnl"].to_numpy(float))
    passes = bool(roll and out["rolling"]["min_win_rate"] >= be)
    out["gate"] = {"min_rolling_win_rate": out["rolling"]["min_win_rate"],
                   "breakeven_win_rate": be, "passes": passes}
    if not roll:
        out["gate"]["reason"] = "fewer trades than rolling window"
    return out


def summary_lines(a: dict) -> list:
    o, r = a["overall"], a["rolling"]
    lines = [f"WINRATE overall={100*o['win_rate']:.1f}% "
             f"breakeven={100*o['breakeven_win_rate']:.1f}% "
             f"payoff={o['payoff_ratio']:.2f} avg_win=${o['avg_win_usd']:.2f} "
             f"avg_loss=${o['avg_loss_usd']:.2f}",
             f"WINRATE rolling60/step10 n={r['n_windows']} "
             f"min={100*r['min_win_rate']:.1f}% median={100*r['median_win_rate']:.1f}% "
             f"max={100*r['max_win_rate']:.1f}% first={100*r['first_win_rate']:.1f}% "
             f"last={100*r['last_win_rate']:.1f}% "
             f"below_be={100*r['frac_below_breakeven']:.1f}% "
             f"below_overall={100*r['frac_below_overall']:.1f}%"]
    for q in a["quarters"]:
        lines.append(f"WINRATE Q{q['quarter']} n={q['trades']} "
                     f"win={100*q['win_rate']:.1f}% net=${q['net_pnl_usd']:.2f} "
                     f"be={100*q['breakeven_win_rate']:.1f}%")
    for name, s in sorted(a["by_coin"].items()):
        lines.append(f"WINRATE coin {name} n={s['trades']} "
                     f"win={100*s['win_rate']:.1f}% net=${s['net_pnl_usd']:.2f} "
                     f"be={100*s['breakeven_win_rate']:.1f}%")
    for name, s in sorted(a["by_underlying"].items()):
        lines.append(f"WINRATE {name} n={s['trades']} "
                     f"win={100*s['win_rate']:.1f}% net=${s['net_pnl_usd']:.2f} "
                     f"be={100*s['breakeven_win_rate']:.1f}%")
    return lines
