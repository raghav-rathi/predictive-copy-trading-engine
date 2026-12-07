"""Copy simulation for slow_copy_v2 — mechanics UNCHANGED from batch 57.

The fill model is identical to ``strategies/slow_copy_book/book.py``
and is reused by import, not copied: ALO entries at the leader's
fill price or better against the NEXT 1h bar, 0.1% slippage cap on
the bar's open (checked first), touch rule (buy fills iff bar low
<= leader px; sell iff bar high >= leader px), exits mirroring the
leader's exit fill with the same rule, fixed $1,000 notional per
copied trade, maker fee 0.015%/leg. Exit-missed trades are marked
at the window-end 1h close (a valuation, not a trade — no exit fee
on the mark).

What changed in v2 is the eligibility screen (eligibility.py) and
the ledger split (gap_ledger.py: realized vs unrealized reported
separately). The simulation itself is deliberately untouched so
batch 57 and batch 58 books are comparable trade-for-trade.
"""

from __future__ import annotations

from strategies.slow_copy_book.book import (  # noqa: F401
    COINS,
    MAKER_FEE_RATE,
    NOTIONAL_USD,
    SLIPPAGE_CAP,
    attempt_leg,
    follower_net_usd,
    last_close_at_or_before,
    leader_edge_usd,
    load_local_candles,
    next_bar,
    simulate,
)

__all__ = [
    "COINS",
    "NOTIONAL_USD",
    "MAKER_FEE_RATE",
    "SLIPPAGE_CAP",
    "load_local_candles",
    "next_bar",
    "last_close_at_or_before",
    "attempt_leg",
    "leader_edge_usd",
    "follower_net_usd",
    "simulate",
]
