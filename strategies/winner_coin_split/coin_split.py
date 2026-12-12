"""Per-coin decomposition core for the dow+hammer pooled book (batch 63).

Question: is the registry winners' pooled edge broad-based across
coins, or is it one coin carrying two passengers? The ledger already
hints at concentration (hammer is "ETH-driven"; dow claims "all 3
coins green" from its original batch-49 window) — this unit checks
both claims on the current window under honest costs.

Method: rerun the pooled book exactly as volatility_regime_gate
does (same signal frames, same risk configs, maker-haircut 9bp RT
primary, taker 11bp sensitivity), collect every closed trade with
its (underlying, coin) tags, then PARTITION those same trades:

  * per coin (BTC/ETH/HYPE, both underlyings pooled);
  * per (slug, coin) cell — 6 cells;
  * leave-one-coin-out (LOCO): pooled book minus each coin.

This is a diagnostic partition of one trade set. Per-coin nets sum
to the pooled net; LOCO books overlap each other by construction.
Nothing here is a new book and no subset may be added to another
as if it were independent capital — never double-count. (Sizing
note: each (slug, coin) run compounds its own $10k, so a coin's
net is the sum of two independently-sized sub-books, matching how
the pooled book itself is built in combine_results.)

Gate (pre-registered in CALIBRATION.md, haircut model): PASS
(edge not single-coin) only if >= 2 of 3 coins are net-positive
AND every leave-one-coin-out book stays net-positive. Reported
honestly either way; taker model is sensitivity only.

Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = ["profit_factor", "trade_metrics", "per_coin",
           "per_slug_coin", "leave_one_coin_out", "evaluate_gate",
           "partition_check"]


def profit_factor(pnls) -> float:
    x = np.asarray(pnls, dtype=float)
    gross_win = float(x[x > 0].sum())
    gross_loss = float(-x[x <= 0].sum())
    if gross_loss > 0:
        return gross_win / gross_loss
    return float("inf") if gross_win > 0 else 0.0


def trade_metrics(trades: pd.DataFrame) -> dict:
    """Trade-level metrics for a (sub)set of closed trades.

    Expects columns net_pnl, gross_pnl, fees_usd. Empty-safe.
    No Sharpe/maxDD: a diagnostic slice has no equity curve of
    its own; those belong to the pooled book (combine_results).
    """
    n = len(trades)
    if n == 0:
        return {"trades": 0, "win_rate": 0.0, "net_pnl_usd": 0.0,
                "gross_pnl_usd": 0.0, "total_fees_usd": 0.0,
                "expectancy_usd": 0.0, "profit_factor": 0.0,
                "net_positive": False}
    net = trades["net_pnl"].to_numpy(float)
    return {
        "trades": int(n),
        "win_rate": float((net > 0).mean()),
        "net_pnl_usd": float(net.sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "expectancy_usd": float(net.mean()),
        "profit_factor": profit_factor(net),
        "net_positive": bool(net.sum() > 0),
    }


def _require_tags(trades: pd.DataFrame) -> None:
    for col in ("underlying", "coin", "net_pnl", "gross_pnl", "fees_usd"):
        if col not in trades.columns:
            raise ValueError(f"trades missing column {col!r}")


def per_coin(trades: pd.DataFrame, coins) -> dict:
    """Metrics per coin, both underlyings pooled. Partition."""
    _require_tags(trades)
    return {coin: trade_metrics(trades[trades["coin"] == coin])
            for coin in coins}


def per_slug_coin(trades: pd.DataFrame, slugs, coins) -> dict:
    """Metrics per (slug, coin) cell: {'slug|COIN': metrics}."""
    _require_tags(trades)
    return {f"{slug}|{coin}": trade_metrics(
                trades[(trades["underlying"] == slug)
                       & (trades["coin"] == coin)])
            for slug in slugs for coin in coins}


def leave_one_coin_out(trades: pd.DataFrame, coins) -> dict:
    """Pooled book with each coin removed: {'excl_BTC': metrics}.

    LOCO books overlap (each keeps 2 of 3 coins) — they test
    dependence on the removed coin, they are not additive books.
    """
    _require_tags(trades)
    return {f"excl_{coin}": trade_metrics(trades[trades["coin"] != coin])
            for coin in coins}


def partition_check(trades: pd.DataFrame, coins) -> dict:
    """Verify per-coin slices exactly partition the pooled trades."""
    _require_tags(trades)
    pooled = trade_metrics(trades)
    slices = per_coin(trades, coins)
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


def evaluate_gate(coin_metrics: dict, loco_metrics: dict) -> dict:
    """Pre-registered gate (CALIBRATION.md): both conditions required.

    PASS only if >= 2 of 3 coins net-positive AND every
    leave-one-coin-out book net-positive. Fails closed on an
    empty/degenerate input (no coins -> no pass).
    """
    coins_pos = sum(1 for m in coin_metrics.values() if m["net_pnl_usd"] > 0)
    loco_all_pos = bool(loco_metrics) and all(
        m["net_pnl_usd"] > 0 for m in loco_metrics.values())
    cond_coins = bool(len(coin_metrics) == 3 and coins_pos >= 2)
    return {
        "coins_net_positive": int(coins_pos),
        "coins_total": int(len(coin_metrics)),
        "at_least_2_of_3_coins_positive": cond_coins,
        "all_leave_one_coin_out_positive": bool(loco_all_pos),
        "passes": bool(cond_coins and loco_all_pos),
    }
