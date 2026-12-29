"""Losing-streak depth + recovery on the pooled dow+hammer book
(batch 80).

Pooled closed trades ordered by exit time (entry_t tiebreak).
A losing streak is a maximal run of net_pnl < 0 (zero breaks
it). For each streak of length >= GATE_MIN_STREAK: depth ($ and
trades) and recovery — the first later trade whose cumulative
PnL regains the pre-streak level; recovery trades/days are
measured from the streak's last trade (also reported from its
first), or unrecovered=True if the curve never regains it by
window end. Also the maximum drawdown episode of the pooled
trade-close cumulative curve (starting at $0): peak, trough,
depth, and trades/days from peak and from trough to regain of
the peak level. Diagnostic only; gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_consecutive_loss_recovery import risk as R

__all__ = ["losing_streaks", "max_drawdown_episode", "analyze",
           "summary_lines"]

DAY_MS = 86_400_000.0


def _ordered(trades: pd.DataFrame) -> pd.DataFrame:
    if len(trades) == 0:
        return trades
    return trades.sort_values(
        ["exit_t", "entry_t"], kind="mergesort").reset_index(drop=True)


def _iso(ms) -> str:
    return pd.Timestamp(int(ms), unit="ms", tz="UTC").strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def losing_streaks(trades: pd.DataFrame,
                   min_len: int = R.GATE_MIN_STREAK) -> list:
    """Every maximal losing streak of length >= min_len, with
    depth and recovery vs the pre-streak cumulative level."""
    tr = _ordered(trades)
    n = len(tr)
    if n == 0:
        return []
    x = tr["net_pnl"].to_numpy(float)
    exit_t = tr["exit_t"].to_numpy(np.int64)
    cum = np.cumsum(x)
    out = []
    i = 0
    while i < n:
        if x[i] >= 0:
            i += 1
            continue
        j = i
        while j + 1 < n and x[j + 1] < 0:
            j += 1
        length = j - i + 1
        if length >= min_len:
            pre = float(cum[i - 1]) if i > 0 else 0.0
            rec = None
            for k in range(j + 1, n):
                if cum[k] >= pre:
                    rec = k
                    break
            row = {
                "start_idx": int(i), "end_idx": int(j),
                "length_trades": int(length),
                "start_exit": _iso(exit_t[i]),
                "end_exit": _iso(exit_t[j]),
                "depth_usd": float(pre - cum[j]),
                "streak_net_usd": float(x[i:j + 1].sum()),
                "pre_streak_cum_usd": pre,
                "cum_at_streak_end_usd": float(cum[j]),
                "recovered": rec is not None,
                "recovery_idx": int(rec) if rec is not None else None,
                "recovery_exit": (_iso(exit_t[rec])
                                  if rec is not None else None),
                "recovery_trades_after_streak": (
                    int(rec - j) if rec is not None else None),
                "recovery_trades_from_streak_start": (
                    int(rec - i + 1) if rec is not None else None),
                "recovery_days_after_streak": (
                    float((exit_t[rec] - exit_t[j]) / DAY_MS)
                    if rec is not None else None),
                "recovery_days_from_streak_start": (
                    float((exit_t[rec] - exit_t[i]) / DAY_MS)
                    if rec is not None else None),
                "trades_remaining_after_streak": int(n - 1 - j),
                "cum_at_window_end_usd": float(cum[-1]),
            }
            if rec is None:
                row["shortfall_at_window_end_usd"] = float(
                    pre - cum[-1])
            out.append(row)
        i = j + 1
    return out


def max_drawdown_episode(trades: pd.DataFrame) -> dict:
    """Largest peak-to-trough decline of the pooled trade-close
    cumulative PnL curve (initial point $0 before trade 0), and
    its recovery to the peak level. Indices are trade indices;
    peak_idx=-1 means the initial $0 point."""
    tr = _ordered(trades)
    n = len(tr)
    if n == 0:
        return {"depth_usd": 0.0, "recovered": True}
    x = tr["net_pnl"].to_numpy(float)
    exit_t = tr["exit_t"].to_numpy(np.int64)
    cum = np.concatenate([[0.0], np.cumsum(x)])  # cum[k+1] after trade k
    peak_val, peak_i = cum[0], 0  # index into cum
    best = (0.0, 0, 0)  # depth, peak cum-idx, trough cum-idx
    for k in range(1, n + 1):
        if cum[k] > peak_val:
            peak_val, peak_i = cum[k], k
        depth = peak_val - cum[k]
        if depth > best[0]:
            best = (float(depth), peak_i, k)
    depth, p, t = best
    peak_level = float(cum[p])
    rec = None
    for k in range(t + 1, n + 1):
        if cum[k] >= peak_level:
            rec = k
            break
    # cum-idx k <-> trade idx k-1; initial point has no exit time,
    # use the first trade's exit as its timestamp anchor.
    def t_of(k):
        return int(exit_t[max(k - 1, 0)])
    return {
        "depth_usd": depth,
        "peak_idx": int(p - 1), "trough_idx": int(t - 1),
        "peak_cum_usd": peak_level,
        "trough_cum_usd": float(cum[t]),
        "peak_exit": _iso(t_of(p)) if p > 0 else None,
        "trough_exit": _iso(t_of(t)),
        "decline_trades": int(t - p),
        "decline_days": float((t_of(t) - t_of(p)) / DAY_MS),
        "recovered": rec is not None,
        "recovery_idx": int(rec - 1) if rec is not None else None,
        "recovery_exit": _iso(t_of(rec)) if rec is not None else None,
        "recovery_trades_from_trough": (
            int(rec - t) if rec is not None else None),
        "recovery_trades_from_peak": (
            int(rec - p) if rec is not None else None),
        "recovery_days_from_trough": (
            float((t_of(rec) - t_of(t)) / DAY_MS)
            if rec is not None else None),
        "recovery_days_from_peak": (
            float((t_of(rec) - t_of(p)) / DAY_MS)
            if rec is not None else None),
        "cum_at_window_end_usd": float(cum[-1]),
    }


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    streaks = losing_streaks(trades)
    all_streaks = losing_streaks(trades, min_len=1)
    rec_trades = [s["recovery_trades_after_streak"]
                  for s in streaks if s["recovered"]]
    rec_days = [s["recovery_days_after_streak"]
                for s in streaks if s["recovered"]]
    unrecovered = [s for s in streaks if not s["recovered"]]
    median_rec = (float(np.median(rec_trades))
                  if rec_trades else None)
    median_ok = bool(not streaks or (median_rec is not None
                     and median_rec
                     <= R.GATE_MAX_MEDIAN_RECOVERY_TRADES))
    passes = bool(n >= R.GATE_MIN_TRADES and median_ok
                  and not unrecovered)
    out = {
        "trades": n,
        "net_pnl_usd": float(x.sum()) if n else 0.0,
        "expectancy_usd": float(x.mean()) if n else 0.0,
        "win_rate": float((x > 0).mean()) if n else 0.0,
        "min_streak": R.GATE_MIN_STREAK,
        "n_losing_streaks_all": len(all_streaks),
        "max_streak_length": max(
            (s["length_trades"] for s in all_streaks), default=0),
        "n_streaks_ge_min": len(streaks),
        "n_unrecovered": len(unrecovered),
        "median_recovery_trades": median_rec,
        "mean_recovery_trades": (float(np.mean(rec_trades))
                                 if rec_trades else None),
        "max_recovery_trades": (int(max(rec_trades))
                                if rec_trades else None),
        "median_recovery_days": (float(np.median(rec_days))
                                 if rec_days else None),
        "max_recovery_days": (float(max(rec_days))
                              if rec_days else None),
        "streaks": streaks,
        "max_drawdown_episode": max_drawdown_episode(trades),
        "gate": {
            "median_recovery_trades": median_rec,
            "max_median_recovery_trades":
                R.GATE_MAX_MEDIAN_RECOVERY_TRADES,
            "n_streaks_ge_min": len(streaks),
            "n_unrecovered": len(unrecovered),
            "min_trades": R.GATE_MIN_TRADES,
            "passes": passes,
        },
    }
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    elif unrecovered:
        out["gate"]["reason"] = "unrecovered streak(s) at window end"
    elif not median_ok:
        out["gate"]["reason"] = "median recovery too slow"
    return out


def summary_lines(a: dict) -> list:
    med = a["median_recovery_trades"]
    lines = [
        f"STREAK-RECOVERY pooled n={a['trades']} "
        f"net=${a['net_pnl_usd']:.2f} "
        f"streaks>={a['min_streak']}={a['n_streaks_ge_min']} "
        f"max_streak={a['max_streak_length']} "
        f"unrecovered={a['n_unrecovered']} "
        f"median_recovery_trades="
        f"{'n/a' if med is None else format(med, '.1f')} "
        f"max_recovery_trades={a['max_recovery_trades']}",
    ]
    for s in a["streaks"]:
        if s["recovered"]:
            rec = (f"recovered in "
                   f"{s['recovery_trades_after_streak']} trades / "
                   f"{s['recovery_days_after_streak']:.1f}d "
                   f"({s['recovery_exit']})")
        else:
            rec = (f"UNRECOVERED by window end "
                   f"(shortfall ${s['shortfall_at_window_end_usd']:.2f}, "
                   f"{s['trades_remaining_after_streak']} trades left)")
        lines.append(
            f"  streak len={s['length_trades']} "
            f"{s['start_exit']}..{s['end_exit']} "
            f"depth=${s['depth_usd']:.2f} {rec}")
    dd = a["max_drawdown_episode"]
    if dd.get("depth_usd"):
        if dd["recovered"]:
            rec = (f"recovered {dd['recovery_trades_from_trough']} "
                   f"trades / {dd['recovery_days_from_trough']:.1f}d "
                   f"after trough ({dd['recovery_exit']})")
        else:
            rec = "UNRECOVERED by window end"
        lines.append(
            f"  maxDD episode depth=${dd['depth_usd']:.2f} "
            f"peak=${dd['peak_cum_usd']:.2f} ({dd['peak_exit']}) "
            f"trough=${dd['trough_cum_usd']:.2f} "
            f"({dd['trough_exit']}) {rec}")
    return lines
