"""Winning-streak anatomy of the winner book (batch 74).

Mirror of batch 73 winner_max_consecutive_losses (longest losing
streak 17, worst streak DD $1,700 — FAIL). Here the upside:
win streaks in exit-time order, pooled and per underlying —
longest win streak (trades and PnL), streaks >=3 / >=5, top
win-streak PnL share of pooled net, and the expected longest
win streak under iid Bernoulli at the observed win rate
(seeded Monte Carlo simulation, SIM_RUNS draws of length n;
state: simulation, not analytic). A winning trade has
net_pnl > 0; zero/loss breaks a streak. Diagnostic only;
gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_consecutive_wins import risk as R

__all__ = ["analyze", "summary_lines", "win_streak_stats",
           "find_win_streaks", "expected_longest_iid"]


def find_win_streaks(pnl: np.ndarray) -> list:
    """Maximal runs where pnl > 0. Each: {start, end (inclusive
    idx), length, pnl_usd}."""
    pnl = np.asarray(pnl, dtype=float)
    out, start = [], None
    for i, p in enumerate(pnl):
        if p > 0:
            if start is None:
                start = i
        elif start is not None:
            out.append({"start": start, "end": i - 1,
                        "length": i - start,
                        "pnl_usd": float(pnl[start:i].sum())})
            start = None
    if start is not None:
        out.append({"start": start, "end": len(pnl) - 1,
                    "length": len(pnl) - start,
                    "pnl_usd": float(pnl[start:].sum())})
    return out


def expected_longest_iid(n: int, p_win: float,
                         n_sims: int = R.SIM_RUNS,
                         seed: int = R.SIM_SEED) -> dict:
    """Seeded Monte Carlo: mean / p95 of the longest run of wins
    in n iid Bernoulli(p_win) draws."""
    if n <= 0 or p_win <= 0:
        return {"method": "seeded Monte Carlo simulation",
                "sims": int(n_sims), "seed": int(seed),
                "expected_longest": 0.0, "p95_longest": 0.0}
    if p_win >= 1:
        return {"method": "seeded Monte Carlo simulation",
                "sims": int(n_sims), "seed": int(seed),
                "expected_longest": float(n), "p95_longest": float(n)}
    rng = np.random.default_rng(seed)
    draws = rng.random((int(n_sims), int(n))) < p_win
    # longest run per row via padded diff on cumulative resets
    longest = np.zeros(int(n_sims), dtype=int)
    cur = np.zeros(int(n_sims), dtype=int)
    for j in range(int(n)):
        cur = np.where(draws[:, j], cur + 1, 0)
        longest = np.maximum(longest, cur)
    return {"method": "seeded Monte Carlo simulation",
            "sims": int(n_sims), "seed": int(seed),
            "expected_longest": float(longest.mean()),
            "p95_longest": float(np.percentile(longest, 95))}


def win_streak_stats(pnl: np.ndarray, pooled_net: float,
                     n_sims: int = R.SIM_RUNS,
                     seed: int = R.SIM_SEED) -> dict:
    pnl = np.asarray(pnl, dtype=float)
    streaks = find_win_streaks(pnl)
    longest = max(streaks, key=lambda s: s["length"], default=None)
    top = max(streaks, key=lambda s: s["pnl_usd"], default=None)
    win_rate = float((pnl > 0).mean()) if len(pnl) else 0.0
    return {
        "trades": int(len(pnl)),
        "winning_trades": int((pnl > 0).sum()),
        "win_rate": win_rate,
        "net_pnl_usd": float(pnl.sum()) if len(pnl) else 0.0,
        "longest_win_streak": int(longest["length"]) if longest else 0,
        "longest_win_streak_pnl_usd":
            float(longest["pnl_usd"]) if longest else 0.0,
        "top_win_streak_pnl_usd":
            float(top["pnl_usd"]) if top else 0.0,
        "top_win_streak_length": int(top["length"]) if top else 0,
        "top_win_streak_share_of_pooled_net":
            float(top["pnl_usd"] / pooled_net)
            if top and pooled_net > 0 else None,
        "win_streaks_ge3": int(sum(s["length"] >= 3 for s in streaks)),
        "win_streaks_ge5": int(sum(s["length"] >= 5 for s in streaks)),
        "win_streaks_total": int(len(streaks)),
        "iid_expected_longest": expected_longest_iid(
            len(pnl), win_rate, n_sims=n_sims, seed=seed),
    }


def _sorted(trades: pd.DataFrame) -> pd.DataFrame:
    if not len(trades):
        return trades
    cols = [c for c in ("exit_t", "entry_t", "underlying", "coin")
            if c in trades.columns]
    return trades.sort_values(cols).reset_index(drop=True) if cols else trades


def analyze(trades: pd.DataFrame, n_sims: int = R.SIM_RUNS) -> dict:
    t = _sorted(trades)
    pooled_net = float(t["net_pnl"].sum()) if len(t) else 0.0
    pooled = win_streak_stats(
        t["net_pnl"].to_numpy(float) if len(t) else np.array([]),
        pooled_net, n_sims=n_sims)
    out = {"trades": int(len(t)), "total_net_pnl_usd": pooled_net,
           "convention": "exit order; net>0 winning, zero/loss "
                         "breaks a win streak; iid expectation by "
                         "seeded Monte Carlo simulation",
           "pooled": pooled, "by_underlying": {}}
    if len(t) and "underlying" in t.columns:
        for slug, g in t.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = win_streak_stats(
                g["net_pnl"].to_numpy(float), pooled_net, n_sims=n_sims)
    share = pooled["top_win_streak_share_of_pooled_net"]
    passes = bool(len(t) >= R.GATE_MIN_TRADES
                  and pooled_net > 0
                  and pooled["longest_win_streak"]
                      >= R.GATE_MIN_LONGEST_WIN_STREAK
                  and share is not None
                  and share <= R.GATE_MAX_TOP_STREAK_SHARE)
    out["gate"] = {
        "longest_win_streak": pooled["longest_win_streak"],
        "gate_min_longest_win_streak": R.GATE_MIN_LONGEST_WIN_STREAK,
        "top_win_streak_pnl_usd": pooled["top_win_streak_pnl_usd"],
        "top_win_streak_share_of_pooled_net": share,
        "gate_max_top_streak_share": R.GATE_MAX_TOP_STREAK_SHARE,
        "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if len(t) < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, s):
        share = s["top_win_streak_share_of_pooled_net"]
        share_s = f"{100 * share:.1f}%" if share is not None else "n/a"
        iid = s["iid_expected_longest"]
        return (f"WINSTREAK {name} n={s['trades']} "
                f"win%={100 * s['win_rate']:.1f} "
                f"longest={s['longest_win_streak']}"
                f"(${s['longest_win_streak_pnl_usd']:.2f}) "
                f"top=${s['top_win_streak_pnl_usd']:.2f}"
                f"(len {s['top_win_streak_length']}, {share_s} of pooled net) "
                f"ge3={s['win_streaks_ge3']} ge5={s['win_streaks_ge5']} "
                f"total={s['win_streaks_total']} "
                f"iid_exp_longest={iid['expected_longest']:.2f} "
                f"p95={iid['p95_longest']:.1f}")
    lines = [fmt("pooled", a["pooled"])]
    for slug, s in sorted(a["by_underlying"].items()):
        lines.append(fmt(slug, s))
    return lines
