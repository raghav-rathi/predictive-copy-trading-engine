"""Capped inverted-mirror fade book (fade_v4).

The v4 delta is the universe (95 wallets) and the sim window
(21 days to 2026-12-09 14:00 UTC), not the mechanics: the capped
engine is inherited unchanged from ``fade_v3`` — same
inverted-mirror entries (ALO maker limit at the leader's fill
price, one-1h-bar touch test, 0.1% adverse slippage cap), same
mirrored-inverted exits, same $500/trade half size, same maker
fee (0.015%/side), same 50-lot book-wide cap and 25% wallet-share
cap, same dir-based fill signing (side "A" is the ASK side —
the user sold).

Re-exported here so ``fade_v4`` is a complete, self-contained
unit mirroring the v3 layout, with one code path for the book.
"""

from strategies.fade_v3.book import (  # noqa: F401
    CANDLE_COINS,
    MAX_OPEN_LOTS,
    MAX_WALLET_SHARE,
    MIN_ENTRIES_FOR_SHARE_CAP,
    MAKER_FEE_RATE,
    NOTIONAL_USD,
    SLIPPAGE_CAP,
    CandleIndex,
    apply_slippage_cap,
    combine_summaries,
    entry_touched,
    load_candles_1h,
    simulate_book,
    simulate_fade,
    summarise,
)
