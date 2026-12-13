"""Long/short decomposition core for the dow+hammer pooled book (batch 64).

Question: is the registry winners' pooled edge two-sided, or one
direction carrying a losing other side? Ledger context: hammer
registered with longs +$4,398 vs shorts -$732; dow's sides are
its legs (long Monday / short Thursday).

Method: rerun the pooled book exactly as winner_coin_split does
(same signal frames, cascade_filter_v2 configs, maker-haircut
9bp RT primary, taker 11bp sensitivity), collect every closed
trade with its (underlying, side) tags, then PARTITION those
same trades:

  * per side (long/short, both underlyings pooled);
  * per (slug, side) cell — 4 cells;
  * leave-one-side-out: pooled book minus each side (exactly
    the opposite side's partition; reported to make the
    dependence explicit, not as an independent book).

No long-only/short-only reruns: a rerun changes sizing paths
and position collisions, so it would not decompose this book.
This is a diagnostic partition of one trade set; per-side nets
sum to the pooled net and subsets must never be added together
as independent capital — never double-count.

Gate (pre-registered in CALIBRATION.md, haircut model): PASS
only if both pooled sides net-positive AND each slug has at
least one net-positive side with >=30 trades.

Paper only.
"""

from __future__ import annotations

import pandas as pd

from strategies.winner_coin_split.coin_split import profit_factor, trade_metrics

__all__ = ["SIDES", "profit_factor", "trade_metrics", "per_side",
           "per_slug_side", "leave_one_side_out", "evaluate_gate",
           "partition_check", "MIN_SIDE_TRADES"]

SIDES = ("long", "short")
MIN_SIDE_TRADES = 30


def _require_tags(trades: pd.DataFrame) -> None:
    for col in ("underlying", "side", "net_pnl", "gross_pnl", "fees_usd"):
        if col not in trades.columns:
            raise ValueError(f"trades missing column {col!r}")
    bad = set(trades["side"].unique()) - set(SIDES)
    if bad:
        raise ValueError(f"unknown side values: {sorted(bad)}")


def per_side(trades: pd.DataFrame, sides=SIDES) -> dict:
    """Metrics per side, both underlyings pooled. Partition."""
    _require_tags(trades)
    return {side: trade_metrics(trades[trades["side"] == side])
            for side in sides}


def per_slug_side(trades: pd.DataFrame, slugs, sides=SIDES) -> dict:
    """Metrics per (slug, side) cell: {'slug|long': metrics}."""
    _require_tags(trades)
    return {f"{slug}|{side}": trade_metrics(
                trades[(trades["underlying"] == slug)
                       & (trades["side"] == side)])
            for slug in slugs for side in sides}


def leave_one_side_out(trades: pd.DataFrame, sides=SIDES) -> dict:
    """Pooled book with each side removed: {'excl_long': metrics}.

    excl_long is exactly the short partition and vice versa —
    these overlap the pooled book by construction and test
    dependence on the removed side; they are not additive books.
    """
    _require_tags(trades)
    return {f"excl_{side}": trade_metrics(trades[trades["side"] != side])
            for side in sides}


def partition_check(trades: pd.DataFrame, sides=SIDES) -> dict:
    """Verify per-side slices exactly partition the pooled trades."""
    _require_tags(trades)
    pooled = trade_metrics(trades)
    slices = per_side(trades, sides)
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


def evaluate_gate(side_metrics: dict, slug_side_cells: dict, slugs,
                  min_trades: int = MIN_SIDE_TRADES) -> dict:
    """Pre-registered gate (CALIBRATION.md): both conditions required.

    PASS only if both pooled sides net-positive AND each slug
    has >=1 side net-positive with >=min_trades trades.
    Fails closed on empty/degenerate input.
    """
    both_sides = bool(len(side_metrics) == 2 and all(
        m["net_pnl_usd"] > 0 for m in side_metrics.values()))
    per_slug = {}
    for slug in slugs:
        cells = [slug_side_cells.get(f"{slug}|{side}") for side in SIDES]
        per_slug[slug] = bool(any(
            c is not None and c["net_pnl_usd"] > 0
            and c["trades"] >= min_trades for c in cells))
    each_slug = bool(slugs) and all(per_slug.values())
    return {
        "sides_net_positive": {s: bool(m["net_pnl_usd"] > 0)
                               for s, m in side_metrics.items()},
        "both_sides_positive": both_sides,
        "slug_has_positive_side_30plus": per_slug,
        "each_slug_has_positive_side": each_slug,
        "min_side_trades": int(min_trades),
        "passes": bool(both_sides and each_slug),
    }
