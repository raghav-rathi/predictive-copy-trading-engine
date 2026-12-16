"""Rolling-window expectancy of the pooled winner book (batch 67).

Question: does the pooled day_of_week_effect+hammer expectancy
persist through the sample, or did it decay / live in one early
stretch? Sorts the SAME pooled closed trades by exit_t (ties
broken by entry_t, underlying, coin where present, for
determinism), then takes rolling windows of 60 trades stepping
10 trades. Windows overlap by construction — a diagnostic on one
trade set, never independent capital, never double-counted.

Per window: expectancy, profit factor, net (plus win rate,
gross, fees). Summary: fraction of windows with positive
expectancy, first vs last window, longest run of consecutive
non-positive-expectancy windows. Gate pre-registered in
CALIBRATION.md (haircut): >=80% of windows positive AND final
window expectancy > 0. Fewer than 60 trades fails closed.
Paper only.
"""

from __future__ import annotations

import pandas as pd

from strategies.winner_coin_split.coin_split import profit_factor
from strategies.winner_rolling_expectancy import risk as R

__all__ = ["analyze", "summary_lines", "rolling_windows", "sort_trades"]


def sort_trades(trades: pd.DataFrame) -> pd.DataFrame:
    keys = [c for c in ("exit_t", "entry_t", "underlying", "coin")
            if c in trades.columns]
    if not keys:
        return trades.reset_index(drop=True)
    return (trades.sort_values(keys, kind="mergesort")
            .reset_index(drop=True))


def rolling_windows(trades: pd.DataFrame,
                    window: int = R.WINDOW_TRADES,
                    step: int = R.STEP_TRADES) -> list:
    """Rolling windows over exit-time-ordered trades."""
    tr = sort_trades(trades)
    out = []
    start = 0
    while start + window <= len(tr):
        g = tr.iloc[start:start + window]
        net = g["net_pnl"].to_numpy(float)
        expectancy = float(net.mean())
        out.append({
            "index": len(out),
            "start_trade": int(start),
            "end_trade_exclusive": int(start + window),
            "trades": int(window),
            "start_exit_t": int(g["exit_t"].iloc[0]),
            "end_exit_t": int(g["exit_t"].iloc[-1]),
            "net_pnl_usd": float(net.sum()),
            "gross_pnl_usd": float(g["gross_pnl"].sum()),
            "total_fees_usd": float(g["fees_usd"].sum()),
            "win_rate": float((net > 0).mean()),
            "profit_factor": profit_factor(net),
            "expectancy_usd": expectancy,
            "positive": bool(expectancy > 0),
        })
        start += step
    return out


def _longest_negative_run(windows: list) -> int:
    """Longest run of consecutive non-positive-expectancy windows."""
    best = run = 0
    for w in windows:
        run = run + 1 if not w["positive"] else 0
        best = max(best, run)
    return int(best)


def analyze(trades: pd.DataFrame) -> dict:
    windows = rolling_windows(trades)
    positive = sum(1 for w in windows if w["positive"])
    frac_positive = positive / len(windows) if windows else 0.0
    first = windows[0] if windows else None
    last = windows[-1] if windows else None
    passes = bool(
        windows
        and frac_positive >= R.GATE_MIN_FRAC_POSITIVE_WINDOWS
        and last["expectancy_usd"] > 0)
    gate = {
        "window_trades": R.WINDOW_TRADES,
        "step_trades": R.STEP_TRADES,
        "windows": int(len(windows)),
        "positive_windows": int(positive),
        "frac_positive_windows": float(frac_positive),
        "min_frac_positive_windows": R.GATE_MIN_FRAC_POSITIVE_WINDOWS,
        "final_window_expectancy_usd": (last["expectancy_usd"]
                                        if last else None),
        "passes": passes,
    }
    if not windows:
        gate["reason"] = (f"fewer than {R.WINDOW_TRADES} trades "
                          f"({len(trades)} pooled)")
    return {
        "trades": int(len(trades)),
        "total_net_pnl_usd": (float(trades["net_pnl"].sum())
                              if len(trades) else 0.0),
        "window_trades": R.WINDOW_TRADES,
        "step_trades": R.STEP_TRADES,
        "windows": windows,
        "windows_total": int(len(windows)),
        "positive_windows": int(positive),
        "frac_positive_windows": float(frac_positive),
        "first_window": first,
        "last_window": last,
        "longest_negative_run": _longest_negative_run(windows),
        "min_expectancy_window": (min(windows,
                                      key=lambda w: w["expectancy_usd"])
                                  if windows else None),
        "max_expectancy_window": (max(windows,
                                      key=lambda w: w["expectancy_usd"])
                                  if windows else None),
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    lines = []
    for w in a["windows"]:
        lines.append(
            f"WINDOW {w['index']} trades[{w['start_trade']}:"
            f"{w['end_trade_exclusive']}) net=${w['net_pnl_usd']:.2f} "
            f"expectancy=${w['expectancy_usd']:.2f} "
            f"PF={w['profit_factor']:.2f} win%={100 * w['win_rate']:.1f}")
    if a["windows"]:
        f, l = a["first_window"], a["last_window"]
        lines.append(
            f"ROLLING windows={a['windows_total']} "
            f"positive={a['positive_windows']} "
            f"frac={a['frac_positive_windows']:.3f} "
            f"first_exp=${f['expectancy_usd']:.2f} "
            f"last_exp=${l['expectancy_usd']:.2f} "
            f"longest_negative_run={a['longest_negative_run']}")
    else:
        lines.append(f"ROLLING windows=0 trades={a['trades']} "
                     f"(need >={a['window_trades']})")
    return lines
