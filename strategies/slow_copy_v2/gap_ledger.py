"""Follower-gap ledger for slow_copy_v2 — realized vs unrealized split.

Batch 57's lesson, applied here: the book's headline number must
NEVER blend mark-to-market into "profit". Batch 57 reported book
net +$452.37 while realized net was -$182.96 — the +$635.28
difference was unrealized MTM on 20 open longs marked at the
window-end close.

Definitions (per copied trade, $1,000 notional, from book.simulate)
--------------------------------------------------------------------
* ``leader_edge_usd`` — leader gross edge (unchanged from v1).
* ``follower_net_usd`` — v1's blended follower net: for filled
  trades it is realized; for exit-missed trades it is entry fee +
  MTM gain to the window-end close; for entry-missed trades $0.
* **Realized net** — cash actually banked: filled trades' follower
  net, PLUS exit-missed trades' entry-leg fee only (``-fees_usd``:
  the entry leg traded, the exit has not — the MTM move on the open
  lot is not cash). Entry-missed trades contribute $0.
* **Unrealized MTM** — the open lots' mark-to-market: for
  exit-missed trades, ``follower_net_usd + fees_usd`` (the gross MTM
  move, fee stripped out). Filled and entry-missed trades
  contribute $0.
* Invariant (tested): realized + unrealized == blended book net.

The gate uses the **realized** book net for the net-positive test.
The median-gap test keeps batch 57's all-trades definition (misses
included — they ARE the gap); the filled-only median gap is
reported alongside for diagnosis.
"""

from __future__ import annotations

from strategies.slow_copy_book.gap_ledger import (  # noqa: F401
    MAX_MEDIAN_GAP_SHARE,
    MIN_COPIED_TRADES,
    summarize as _summarize_v1,
)

__all__ = [
    "MIN_COPIED_TRADES",
    "MAX_MEDIAN_GAP_SHARE",
    "split_realized_unrealized",
    "summarize",
    "summarize_window",
    "gate_verdict",
]


def split_realized_unrealized(trades: list[dict]) -> dict:
    """Split the blended follower net into realized cash and open-lot
    MTM. Returns ``{"realized_net_usd", "unrealized_mtm_usd",
    "n_open_lots", "realized_fees_usd"}``.

    * filled: full follower net is realized.
    * exit-missed: realized = -entry fee; unrealized = MTM move.
    * entry-missed: $0 both ways.
    """
    realized = 0.0
    unrealized = 0.0
    realized_fees = 0.0
    n_open = 0
    for t in trades:
        status = t.get("status")
        if status == "filled":
            realized += float(t["follower_net_usd"])
            realized_fees += float(t["fees_usd"])
        elif status == "exit-missed":
            # Entry leg traded (fee is a realized cost); the MTM
            # move to the window-end close is unrealized.
            realized += -float(t["fees_usd"])
            realized_fees += float(t["fees_usd"])
            unrealized += float(t["follower_net_usd"]) + float(t["fees_usd"])
            n_open += 1
        # entry-missed: $0 realized, $0 unrealized.
    return {
        "realized_net_usd": realized,
        "unrealized_mtm_usd": unrealized,
        "n_open_lots": n_open,
        "realized_fees_usd": realized_fees,
    }


def summarize(trades: list[dict]) -> dict:
    """Ledger summary over copied trades (v1 fields + split).

    ``book_net_usd`` from v1 is renamed ``book_net_blended_usd``
    here on purpose: nothing downstream should quote the blended
    number as profit. The headline fields are ``realized_net_usd``
    and ``unrealized_mtm_usd``.
    """
    out = _summarize_v1(trades)
    split = split_realized_unrealized(trades)
    # Rename the blended totals so they cannot be quoted as profit.
    out["book_net_blended_usd"] = out.pop("book_net_usd")
    out["total_follower_net_blended_usd"] = out.pop(
        "total_follower_net_usd")
    out["realized_net_usd"] = split["realized_net_usd"]
    out["unrealized_mtm_usd"] = split["unrealized_mtm_usd"]
    out["n_open_lots"] = split["n_open_lots"]
    out["realized_fees_usd"] = split["realized_fees_usd"]
    out["total_follower_net_realized_usd"] = split["realized_net_usd"]
    return out


def summarize_window(trades: list[dict], start_ms: int,
                     end_ms: int) -> dict:
    """Ledger summary for trades whose leader entry falls in a window."""
    sub = [t for t in trades if start_ms <= t["entry_ts_ms"] < end_ms]
    out = summarize(sub)
    out["window"] = (start_ms, end_ms)
    return out


def gate_verdict(summary: dict) -> dict:
    """Evaluate the ledger gate (v2).

    PASS iff: >= 100 copied trades AND median gap < 25% of the
    median leader edge per trade AND the book is net-positive after
    fees **on a realized basis** (``realized_net_usd`` > 0).
    INCONCLUSIVE when the sample is below 100 trades. Anything else
    is FAIL, with reasons. Unrealized MTM never counts toward the
    net-positive test.
    """
    reasons: list[str] = []
    n = summary.get("n", 0)
    if n < MIN_COPIED_TRADES:
        return {
            "verdict": "INCONCLUSIVE",
            "reasons": [f"only {n} copied trades (< {MIN_COPIED_TRADES})"],
        }
    share = summary.get("median_gap_share")
    if share is None:
        reasons.append("median leader edge <= 0 (no edge to preserve)")
    elif share >= MAX_MEDIAN_GAP_SHARE:
        reasons.append(
            f"median gap {share:.1%} of leader edge "
            f"(>= {MAX_MEDIAN_GAP_SHARE:.0%})"
        )
    realized = summary.get("realized_net_usd", 0.0)
    if realized <= 0:
        reasons.append(
            f"realized book net ${realized:,.2f} after fees "
            f"(not positive; unrealized MTM "
            f"${summary.get('unrealized_mtm_usd', 0.0):,.2f} excluded)")
    return {
        "verdict": "PASS" if not reasons else "FAIL",
        "reasons": reasons,
    }
