"""Signed 1m-grid markout scoring for markout_v2 (batch 60).

Re-export of ``strategies.markout_1m.markout`` (batch 59): the
math, horizons (60s / 300s / 600s), dir-first signing, and
notional-weighted scoring are unchanged, so batch 59 and batch
60 numbers are directly comparable. The only difference is the
price source: the run script passes a combined lookup (local 1m
archive for BTC/ETH/HYPE + live 1m cache for other coins) for
the 60s horizon, instead of the live 1m cache alone.

Definitions (Zhai; see the markout_1m docstring)::

    markout_bp = side_sign * (mid(t + Δ) - px) / px * 10_000

Signing is DIR-FIRST (batch-57 lesson): ``dir`` decides the
sign; Hyperliquid ``side`` ("B" = bid/buy, "A" = ask/sell) is
only a fallback. Never sign from ``side`` alone.
"""

from __future__ import annotations

from strategies.markout_1m.markout import (  # noqa: F401  (re-exported)
    HORIZONS_S,
    MIN_FILLS_PER_WINDOW,
    fill_notional,
    fill_price,
    fill_time_ms,
    max_drawdown_usd,
    net_pnl,
    notional_weighted_markout,
    rank_wallets,
    score_wallet,
    score_wallets,
    side_sign,
    signed_markout_bp,
)

__all__ = [
    "HORIZONS_S",
    "MIN_FILLS_PER_WINDOW",
    "score_wallet",
    "score_wallets",
    "rank_wallets",
    "signed_markout_bp",
    "side_sign",
    "fill_notional",
    "fill_price",
    "fill_time_ms",
    "max_drawdown_usd",
    "net_pnl",
    "notional_weighted_markout",
]
