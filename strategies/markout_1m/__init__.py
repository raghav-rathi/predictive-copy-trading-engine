"""Markout persistence on 1m candles — the 60s gate, properly testable.

Ledger experiment #2, batch 59. Batches 57–58 could not evaluate
the 60s markout gate: Hyperliquid's public ``candleSnapshot``
serves only the most recent ~5,000 1m candles (~3.5 days), so
their 10-day windows had zero 1m coverage in W1. This unit
closes the open thread from batch 58 ("collect 1m candles live
before re-running the markout gate") by shrinking the windows to
fit inside the retained 1m range — two adjacent 36h windows —
and scoring signed markouts at 1m / 5m / 10m horizons (60s /
300s / 600s) from the 1m grid itself, plus validating the
5m-candle proxy against the true 1m markouts on the overlap.

Retention, verified live 2026-12-08 14:17 UTC (see BACKTEST.md):
a 10-day-back 1m request for BTC returned exactly 5,000 bars,
earliest 2026-12-05T02:58:59.999Z — 83.3h / ~3.47 days. Batch
57's "~3.5 days" claim is confirmed, not assumed.

Windows (verified with ``date -d``, UTC):

    W1 2026-12-05 12:00 -> 2026-12-07 00:00 UTC
    W2 2026-12-07 00:00 -> 2026-12-08 12:00 UTC

Gate (same as batches 57–58): Spearman rho > 0.3 with >= 8
qualifying wallets (>= 10 fills in each window). Below 8 the
result is INCONCLUSIVE.

Reuse: fill fetching, candle paging, markout math and Spearman
come from ``strategies.markout_scorer`` and
``strategies.markout_universe`` by import; this package adds the
1m retention probe, the 36h-window design, the 300s horizon, the
1m-grid scoring, and the append-only 1m candle cache
(``scripts/collect_1m.py``) so future batches accumulate real 1m
history instead of re-probing a 3.5-day window.
"""

from strategies.markout_1m import fetch_1m, markout, persistence

__all__ = ["fetch_1m", "markout", "persistence"]
