"""Slow-copy paper book v4 (batch 60, ledger experiment #3).

Copy only slow, skilled leaders — as a maker — with a
wallet-labeled follower-gap ledger and a queue-aware ALO fill
model. Advances batch 59's ``slow_copy_v3`` on three points:

1. **Wallet-labeled gap ledger** — every copied trade and every
   gap is attributed to its wallet (v3's pooled median gap hid
   W1 344.5% / W2 129.8% and could not say which wallet the gap
   belonged to).
2. **Fills-first gating order** — wallets are screened by fill
   feasibility (median hold >= 4h AND expected ALO fill rate)
   BEFORE markout ranking, since v3's 20.6% fill rate (431 /
   2,095) and "follower fills the losers, misses the winners"
   is the binding failure, not the markout screen.
3. **Queue-aware trade-through fill model** — replaces v3's
   touch-fill (``low <= limit``) with a model grounded in
   Albers et al. (arXiv:2502.18625: fill probability vs
   post-fill returns trade-off; front-of-queue fills can be
   positive, back-of-queue fills negative) and the stratmill
   queue-sim note (https://stratmill.com/blog/your-limit-order-didnt-fill/ —
   touch is not a fill; a limit order fills only when the
   market trades through its price, against a queue ahead of
   it). A buy ALO at limit L fills only when a 1h bar's low
   trades STRICTLY below L (``low < L``); a sell only when a
   bar's high trades strictly above L. A mere touch
   (``low == L``) does NOT fill — the follower is at the back
   of the queue at that level and the touch is absorbed by the
   queue ahead. Patience is 3 bars (the leader holds >= 4h
   median, so waiting up to 3h for an entry is consistent with
   slow copying); the 0.1% slippage cap on each bar's open is
   still checked first, per bar.

Paper only: strategies run on historical/backtest data and
paper signals only; never wired to live execution.
"""

from __future__ import annotations
