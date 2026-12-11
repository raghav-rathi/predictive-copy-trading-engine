"""Winner leave-one-out concentration audit core (batch 62).

Diagnostic meta-unit, no signal logic of its own. The runner runs
the two registry winners (day_of_week_effect, hammer) unfiltered
under the maker-haircut 9bp RT cost model (cascade_filter_v2/risk.py
configs), pools their closed trades, and this module re-slices that
ONE pooled trade set:

- leave-one-coin-out, leave-one-weekday-out (entry weekday, UTC),
  leave-one-month-out (entry month, UTC) combined net;
- top-5 / top-10 trade share of combined net;
- per-coin and per-weekday contribution tables.

Exclusions are arithmetic on closed trades, NOT backtest reruns:
removing a weekday's/month's trades does not let replacement trades
in and does not re-size the survivors (equity compounding is frozen
as traded). For coins the arithmetic is also the rerun answer, since
each (underlying, coin) book is an independent $10k account. Every
slice is a diagnostic re-cut of the same trades — slices overlap
and must never be summed or double-counted as separate books.

Gate (pre-registered in CALIBRATION.md): PASS only if no single
exclusion (coin, weekday, or month) flips combined net negative
AND the top-10 trades account for < 50% of combined net.

Paper only.
"""

import numpy as np
import pandas as pd

START_MS = 1773525600000
END_MS = 1796997600000  # exclusive; last bar 2026-12-11 13:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def profit_factor(pnls) -> float:
    x = np.asarray(pnls, dtype=float)
    gross_win = float(x[x > 0].sum())
    gross_loss = float(-x[x <= 0].sum())
    if gross_loss > 0:
        return gross_win / gross_loss
    return float("inf") if gross_win > 0 else 0.0


def trade_metrics(trades: pd.DataFrame) -> dict:
    """Trade-level metrics for a (sub)set of closed trades.

    No Sharpe/maxDD: a diagnostic slice has no equity curve of its
    own. Those are reported only for the real combined book, whose
    equity curve the runner builds via combine_results.
    """
    n = len(trades)
    if n == 0:
        return {"trades": 0, "win_rate": 0.0, "net_pnl_usd": 0.0,
                "gross_pnl_usd": 0.0, "total_fees_usd": 0.0,
                "expectancy_usd": 0.0, "profit_factor": 0.0}
    net = trades["net_pnl"].to_numpy(float)
    return {
        "trades": int(n),
        "win_rate": float((net > 0).mean()),
        "net_pnl_usd": float(net.sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "expectancy_usd": float(net.mean()),
        "profit_factor": profit_factor(net),
    }


def annotate_trades(trades: pd.DataFrame) -> pd.DataFrame:
    """Add entry weekday/month (UTC) columns from entry_t (ms).

    entry_t is the execution bar's open timestamp, so the weekday
    is the weekday the position was actually opened, UTC.
    """
    out = trades.copy()
    entry = pd.to_datetime(out["entry_t"], unit="ms", utc=True)
    out["entry_weekday"] = [WEEKDAYS[d] for d in entry.dt.dayofweek]
    out["entry_month"] = entry.dt.strftime("%Y-%m")
    return out


def contribution_table(trades: pd.DataFrame, key: str,
                       order=None) -> dict:
    """Per-group contribution: metrics + share of combined net.

    Shares can exceed 100% or be negative when other groups lose;
    that is the concentration signal, reported as-is.
    """
    total_net = float(trades["net_pnl"].sum()) if len(trades) else 0.0
    groups = list(order) if order else sorted(trades[key].unique())
    table = {}
    for g in groups:
        sub = trades[trades[key] == g]
        m = trade_metrics(sub)
        m["share_of_net"] = (m["net_pnl_usd"] / total_net
                             if total_net != 0 else 0.0)
        table[str(g)] = m
    return table


def leave_one_out(trades: pd.DataFrame, key: str, order=None) -> dict:
    """Combined net with each group of `key` removed in turn."""
    groups = list(order) if order else sorted(trades[key].unique())
    out = {}
    for g in groups:
        kept = trades[trades[key] != g]
        removed = trades[trades[key] == g]
        out[str(g)] = {
            "removed_trades": int(len(removed)),
            "removed_net_usd": float(removed["net_pnl"].sum()),
            "kept": trade_metrics(kept),
        }
    return out


def top_k_share(trades: pd.DataFrame, ks=(5, 10)) -> dict:
    """Share of combined net carried by the k largest winning trades."""
    net = np.sort(trades["net_pnl"].to_numpy(float))[::-1]
    total = float(net.sum())
    out = {}
    for k in ks:
        top = net[:k]
        out[str(k)] = {
            "k": int(k),
            "top_k_net_usd": float(top.sum()),
            "share_of_net": float(top.sum() / total) if total != 0 else 0.0,
            "smallest_in_top_k_usd": float(top[-1]) if len(top) else 0.0,
        }
    return out


def evaluate_gate(loo_by_key: dict, top10_share: float) -> dict:
    """Pre-registered gate (CALIBRATION.md): both conditions required.

    loo_by_key: {"coin": {...}, "entry_weekday": {...},
                 "entry_month": {...}} as built by leave_one_out.
    A kept net of exactly zero counts as flipped (not positive).
    """
    worst = {}
    flips = []
    for key, loo in loo_by_key.items():
        worst_group, worst_net = None, None
        for group, row in loo.items():
            kept_net = row["kept"]["net_pnl_usd"]
            if worst_net is None or kept_net < worst_net:
                worst_group, worst_net = group, kept_net
            if kept_net <= 0:
                flips.append(f"{key}={group}")
        worst[key] = {"group": worst_group, "kept_net_usd": worst_net}
    cond_no_flip = len(flips) == 0
    cond_top10 = bool(top10_share < 0.50)
    return {
        "no_single_exclusion_flips_net_negative": bool(cond_no_flip),
        "flipping_exclusions": flips,
        "worst_exclusion_by_key": worst,
        "top10_share_of_net": float(top10_share),
        "top10_share_lt_50pct": cond_top10,
        "passes": bool(cond_no_flip and cond_top10),
    }
