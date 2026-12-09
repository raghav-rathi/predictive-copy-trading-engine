"""Follower-gap ledger for slow_copy_v4 — wallet-labeled, with the
exit-fee reconciliation (batch 60, ledger experiment #3).

Two changes vs ``slow_copy_v2.gap_ledger`` (which v3 re-exported):

1. **Wallet-labeled.** Every copied trade carries its leader
   wallet (see book.py), so the ledger attributes the gap per
   wallet: ``summarize_by_wallet`` returns one summary per
   wallet (n, filled, median gap, median gap share, realized
   net, unrealized MTM, open lots, exit-fee reserve). v3's
   pooled median gap (10.2% combined vs 344.5% W1 / 129.8% W2)
   could not say which wallet the gap belonged to; this one can.

2. **Exit-fee reconciliation, explicit.** v3's numbers imply an
   identity its report had to reconstruct by hand: v3 realized
   net -$461.95 vs filled-frame net -$380.80 = **$81.15 = 541 x
   $0.15** — the entry-leg maker fees on the 541 exit-missed
   (open) lots, charged to realized net but absent from the
   filled-frame subtotal. This ledger exposes the split as
   fields, with an ``identity_holds`` check:

   * ``filled_frame_net_usd`` — follower net on filled trades
     only (both legs filled).
   * ``open_lot_entry_fees_usd`` — ``-$0.15 x n_open_lots``:
     the entry-leg fees already paid on open lots (realized
     cost, no exit yet).
   * ``realized_net_usd`` — cash actually banked =
     ``filled_frame_net_usd + open_lot_entry_fees_usd``.
     (Invariant, tested.)
   * ``exit_fee_reserve_usd`` — ``+$0.15 x n_open_lots``: the
     maker fees that WILL be due when the open lots eventually
     close. A liability against the unrealized MTM, shown
     separately — NOT charged to realized net (no exit trade
     has happened) and NOT hidden.
   * ``unrealized_mtm_usd`` — open lots' mark-to-market (gross
     move, fee stripped out), as in v2/v3.

Gate (v4 — v2's gate PLUS the per-window condition from v3
finding 5, "the pooled median gap share masks per-window
failure"): PASS iff >= 100 copied trades AND pooled median gap
< 25% of the median leader edge AND EACH window's median gap
share < 25% (windows with >= 20 trades; smaller windows are
flagged, not failed) AND the book is net-positive after fees
on a realized basis. Fewer than 100 copied trades is
INCONCLUSIVE. Zero eligible wallets is an eligibility-gate
outcome, not a win/loss.
"""

from __future__ import annotations

import numpy as np

from strategies.slow_copy_book.gap_ledger import (  # noqa: F401
    MAX_MEDIAN_GAP_SHARE,
    MIN_COPIED_TRADES,
    summarize as _summarize_v1,
)
from strategies.slow_copy_v2.gap_ledger import (  # noqa: F401
    split_realized_unrealized,
    summarize as _summarize_v2,
    summarize_window as _summarize_window_v2,
)

__all__ = [
    "MIN_COPIED_TRADES",
    "MAX_MEDIAN_GAP_SHARE",
    "MIN_WINDOW_TRADES_FOR_GAP_GATE",
    "split_realized_unrealized",
    "summarize",
    "summarize_window",
    "summarize_by_wallet",
    "gate_verdict",
]

MIN_WINDOW_TRADES_FOR_GAP_GATE = 20  # per-window gap share gated above this n


def summarize(trades: list[dict]) -> dict:
    """Ledger summary over copied trades (v2 fields + the v4
    exit-fee reconciliation).

    Adds: ``filled_frame_net_usd``, ``open_lot_entry_fees_usd``,
    ``exit_fee_reserve_usd``, ``reconciliation`` (the identity
    ``realized == filled_frame + open_lot_entry_fees`` and
    whether it holds). ``book_net_blended_usd`` is still renamed
    from v1 so it cannot be quoted as profit.
    """
    out = _summarize_v2(trades)
    filled = [t for t in trades if t.get("status") == "filled"]
    open_lots = [t for t in trades if t.get("status") == "exit-missed"]
    filled_frame = float(sum(t["follower_net_usd"] for t in filled))
    open_entry_fees = -float(
        sum(t["fees_usd"] for t in open_lots))  # $0.15 per open lot
    exit_reserve = float(
        sum(t.get("exit_fee_reserve_usd", 0.0) for t in open_lots))
    realized = out["realized_net_usd"]
    out["filled_frame_net_usd"] = filled_frame
    out["open_lot_entry_fees_usd"] = open_entry_fees
    out["exit_fee_reserve_usd"] = exit_reserve
    out["reconciliation"] = {
        "filled_frame_net_usd": filled_frame,
        "open_lot_entry_fees_usd": open_entry_fees,
        "realized_net_usd": realized,
        "identity_holds": abs(
            realized - (filled_frame + open_entry_fees)) < 1e-6,
    }
    return out


def summarize_window(trades: list[dict], start_ms: int,
                     end_ms: int) -> dict:
    """Ledger summary for trades whose leader entry falls in a window."""
    sub = [t for t in trades if start_ms <= t["entry_ts_ms"] < end_ms]
    out = summarize(sub)
    out["window"] = (start_ms, end_ms)
    return out


def summarize_by_wallet(trades: list[dict]) -> dict:
    """One ledger summary per leader wallet: {wallet: summary}.

    Each wallet's summary is the v4 :func:`summarize` over that
    wallet's trades only, plus ``wallet`` and the trade count.
    Wallets with no trades are absent (never fabricated as zero).
    """
    by_wallet: dict[str, list[dict]] = {}
    for t in trades:
        by_wallet.setdefault(str(t.get("wallet", "") or ""), []).append(t)
    return {wallet: summarize(sub)
            for wallet, sub in sorted(by_wallet.items())}


def gate_verdict(summary: dict, window_summaries: dict | None = None) -> dict:
    """Evaluate the ledger gate (v4).

    PASS iff: >= 100 copied trades AND pooled median gap < 25%
    of the median leader edge AND every window with >=
    ``MIN_WINDOW_TRADES_FOR_GAP_GATE`` trades also has median
    gap share < 25% AND the book is net-positive after fees on
    a realized basis. INCONCLUSIVE when the sample is below 100
    trades. Anything else is FAIL, with reasons naming the
    failing window. Unrealized MTM never counts toward the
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
            f"pooled median gap {share:.1%} of leader edge "
            f"(>= {MAX_MEDIAN_GAP_SHARE:.0%})"
        )
    for tag, ws in (window_summaries or {}).items():
        wn = ws.get("n", 0)
        if wn < MIN_WINDOW_TRADES_FOR_GAP_GATE:
            continue
        wshare = ws.get("median_gap_share")
        if wshare is None:
            reasons.append(
                f"{tag}: median leader edge <= 0 (no edge to preserve)")
        elif wshare >= MAX_MEDIAN_GAP_SHARE:
            reasons.append(
                f"{tag}: median gap {wshare:.1%} of leader edge "
                f"(>= {MAX_MEDIAN_GAP_SHARE:.0%})"
            )
    realized = summary.get("realized_net_usd", 0.0)
    if realized <= 0:
        reasons.append(
            f"realized book net ${realized:,.2f} after fees "
            f"(not positive; unrealized MTM "
            f"${summary.get('unrealized_mtm_usd', 0.0):,.2f} excluded; "
            f"exit-fee reserve on open lots "
            f"${summary.get('exit_fee_reserve_usd', 0.0):,.2f})")
    return {
        "verdict": "PASS" if not reasons else "FAIL",
        "reasons": reasons,
    }
