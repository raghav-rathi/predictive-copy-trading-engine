"""Per-entry-weekday profile core for dow (+ hammer control), batch 64.

Question: is day_of_week_effect just Thursday? Trades are
bucketed by entry weekday (UTC, from the harness `entry_t` ms
timestamp; Monday=0 .. Sunday=6). dow by construction enters
only Mondays (long) and Thursdays (short), so its profile has
at most two populated weekdays and ex-Thursday == Monday leg;
hammer has no calendar construction and serves as the control
profile on the same window.

Method: rerun the pooled dow+hammer book exactly as
winner_coin_split does (cascade_filter_v2 configs, maker-
haircut 9bp RT primary, taker 11bp sensitivity), then
PARTITION each slug's closed trades by entry weekday, plus
dow ex-Thursday and Thursday-only complementary partitions
and Thursday's share of dow net. Diagnostic partition of one
trade set — weekday nets sum to the slug net; never
double-count subsets as separate books.

Gate (pre-registered in CALIBRATION.md, haircut model): PASS
(broad calendar effect) only if ex-Thursday dow net-positive
AND >=3 dow entry weekdays net-positive; else FAIL.

Paper only.
"""

from __future__ import annotations

import pandas as pd

from strategies.winner_coin_split.coin_split import profit_factor, trade_metrics

__all__ = ["WEEKDAY_NAMES", "THURSDAY", "profit_factor", "trade_metrics",
           "entry_weekday", "per_weekday", "ex_thursday",
           "thursday_only", "thursday_share", "evaluate_gate",
           "partition_check"]

WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
THURSDAY = 3  # Monday=0


def _require_tags(trades: pd.DataFrame) -> None:
    for col in ("entry_t", "net_pnl", "gross_pnl", "fees_usd"):
        if col not in trades.columns:
            raise ValueError(f"trades missing column {col!r}")


def entry_weekday(trades: pd.DataFrame) -> pd.Series:
    """UTC entry weekday (Mon=0..Sun=6) from entry_t epoch ms."""
    _require_tags(trades)
    ts = pd.to_datetime(trades["entry_t"], unit="ms", utc=True)
    return ts.dt.weekday.astype(int)


def _with_weekday(trades: pd.DataFrame) -> pd.DataFrame:
    out = trades.copy()
    out["_entry_weekday"] = entry_weekday(trades).to_numpy()
    return out


def per_weekday(trades: pd.DataFrame) -> dict:
    """Metrics per entry weekday, all 7 keys Mon..Sun. Partition.

    Empty weekdays report zero trades / $0 (not positive).
    """
    tagged = _with_weekday(trades)
    return {name: trade_metrics(tagged[tagged["_entry_weekday"] == i])
            for i, name in enumerate(WEEKDAY_NAMES)}


def ex_thursday(trades: pd.DataFrame) -> dict:
    """Metrics for trades NOT entered on a Thursday (UTC)."""
    tagged = _with_weekday(trades)
    return trade_metrics(tagged[tagged["_entry_weekday"] != THURSDAY])


def thursday_only(trades: pd.DataFrame) -> dict:
    """Metrics for trades entered on a Thursday (UTC)."""
    tagged = _with_weekday(trades)
    return trade_metrics(tagged[tagged["_entry_weekday"] == THURSDAY])


def thursday_share(trades: pd.DataFrame):
    """Thursday net / total net; None when total net is 0.

    Can exceed 1 or be negative when the ex-Thursday book has
    the opposite sign — that is the concentration signal.
    """
    total = trade_metrics(trades)["net_pnl_usd"]
    if total == 0:
        return None
    return float(thursday_only(trades)["net_pnl_usd"] / total)


def partition_check(trades: pd.DataFrame) -> dict:
    """Verify weekday slices exactly partition the slug's trades."""
    pooled = trade_metrics(trades)
    slices = per_weekday(trades)
    return {
        "pooled_trades": pooled["trades"],
        "slice_trades_sum": sum(m["trades"] for m in slices.values()),
        "pooled_net_usd": pooled["net_pnl_usd"],
        "slice_net_sum_usd": sum(m["net_pnl_usd"] for m in slices.values()),
        "partitions_exactly": bool(
            pooled["trades"] == sum(m["trades"] for m in slices.values())
            and abs(pooled["net_pnl_usd"]
                    - sum(m["net_pnl_usd"] for m in slices.values())) < 1e-6),
    }


def evaluate_gate(weekday_metrics: dict, ex_thursday_metrics: dict) -> dict:
    """Pre-registered gate (CALIBRATION.md): both conditions required.

    PASS only if ex-Thursday net > 0 AND >=3 weekdays
    net-positive. Fails closed on empty/degenerate input.
    """
    positive = [name for name, m in weekday_metrics.items()
                if m["net_pnl_usd"] > 0]
    ex_pos = bool(ex_thursday_metrics
                  and ex_thursday_metrics.get("net_pnl_usd", 0.0) > 0)
    breadth = bool(len(weekday_metrics) == 7 and len(positive) >= 3)
    return {
        "ex_thursday_net_usd": float(
            ex_thursday_metrics.get("net_pnl_usd", 0.0))
        if ex_thursday_metrics else 0.0,
        "ex_thursday_positive": ex_pos,
        "weekdays_net_positive": positive,
        "weekdays_positive_count": int(len(positive)),
        "at_least_3_weekdays_positive": breadth,
        "passes": bool(ex_pos and breadth),
    }
