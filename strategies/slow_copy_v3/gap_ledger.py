"""Follower-gap ledger for slow_copy_v3 — realized vs unrealized split.

Re-export of ``strategies.slow_copy_v2.gap_ledger`` (batch 58):
per copied trade, leader gross edge vs follower realized net, with
realized cash and open-lot MTM reported separately. The blended
book net is never quoted as profit; the gate uses the **realized**
book net for the net-positive test.

Gate (stated up front): PASS iff >= 100 copied trades AND median
gap < 25% of the median leader edge per trade AND the book is
net-positive after fees on a realized basis. Fewer than 100 copied
trades is INCONCLUSIVE. Zero eligible wallets is an
eligibility-gate outcome, not a win/loss.
"""

from __future__ import annotations

from strategies.slow_copy_v2.gap_ledger import (  # noqa: F401
    MAX_MEDIAN_GAP_SHARE,
    MIN_COPIED_TRADES,
    gate_verdict,
    split_realized_unrealized,
    summarize,
    summarize_window,
)

__all__ = [
    "MIN_COPIED_TRADES",
    "MAX_MEDIAN_GAP_SHARE",
    "split_realized_unrealized",
    "summarize",
    "summarize_window",
    "gate_verdict",
]
