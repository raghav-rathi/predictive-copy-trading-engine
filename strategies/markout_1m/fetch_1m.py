"""1m candle fetching + retention probe for markout_1m (batch 59).

Reuses ``strategies.markout_scorer.fetch``'s ``api_post`` (0.5s
pacing, 3 attempts on 429/5xx/drops with exponential backoff),
``fetch_candles`` and ``CandleCache`` — this module adds only the
retention measurement and the 1m-specific wrappers. No pandas
here (nothing pandas-version-sensitive): stdlib + numpy via the
markout_scorer imports only.

Retention (the binding constraint for the whole experiment):
``candleSnapshot`` serves only the most recent ~5,000 candles
per interval. :func:`probe_retention` measures it live instead
of trusting the batch-57 number: it requests 1m candles from
``days_back`` days ago and records how many bars actually come
back and the earliest bar's timestamp. Probed 2026-12-08:
exactly 5,000 bars, earliest 2026-12-05T02:58:59.999Z — 83.3h,
~3.47 days. Batch 57's "~3.5 days" is confirmed.
"""

from __future__ import annotations

import time

from strategies.markout_scorer.fetch import (  # noqa: F401  (re-exported)
    CandleCache,
    api_post,
    fetch_candles,
    ms_to_iso,
)

INTERVAL_MS = 60_000
RETENTION_CAP_CANDLES = 5_000  # endpoint serves ~5,000 candles/interval
RETENTION_SAFETY_CANDLES = 4_900  # CandleCache's margin under the cap
PROBE_DAYS_BACK = 10


def probe_retention(coin: str = "BTC", days_back: int = PROBE_DAYS_BACK,
                    now_ms: int | None = None) -> dict:
    """Measure 1m candle retention live for ``coin``.

    Requests 1m candles from ``days_back`` days ago to now and
    reports what actually came back. Returns {"coin",
    "requested_start_ms", "now_ms", "bars", "earliest_ms",
    "earliest_iso", "latest_ms", "latest_iso", "span_hours",
    "retention_days", "cap_hit"} where ``cap_hit`` is True when
    exactly RETENTION_CAP_CANDLES bars were returned (the
    endpoint truncated the request at its ~5,000-candle cap).
    ``earliest_ms`` is None when no bars were returned.
    """
    now = now_ms if now_ms is not None else int(time.time() * 1000)
    start = now - days_back * 24 * 3600 * 1000
    bars = fetch_candles(coin, start, now, interval="1m")
    if bars:
        earliest = bars[0]["T"]
        latest = bars[-1]["T"]
        span_hours = (latest - earliest) / 3_600_000.0
    else:
        earliest = latest = None
        span_hours = 0.0
    return {
        "coin": coin,
        "requested_start_ms": start,
        "requested_start_iso": ms_to_iso(start),
        "now_ms": now,
        "now_iso": ms_to_iso(now),
        "bars": len(bars),
        "earliest_ms": earliest,
        "earliest_iso": ms_to_iso(earliest) if earliest else None,
        "latest_ms": latest,
        "latest_iso": ms_to_iso(latest) if latest else None,
        "span_hours": round(span_hours, 2),
        "retention_days": round(span_hours / 24.0, 3),
        "cap_hit": len(bars) >= RETENTION_CAP_CANDLES,
    }


def fetch_1m_candles(coin: str, start_ms: int, end_ms: int) -> list:
    """1m candles for ``coin`` in [start_ms, end_ms), normalized
    to dicts with T/o/h/l/c as floats, sorted by T. Empty list on
    a bad payload (never raises for a bad payload)."""
    return fetch_candles(coin, start_ms, end_ms, interval="1m")


def new_1m_cache(start_ms: int, end_ms: int,
                 now_ms: int | None = None) -> CandleCache:
    """A ``CandleCache`` fixed to the 1m interval over
    [start_ms, end_ms]. Its ``servable_start_ms`` is
    ``now - 4,900 * 60,000`` — ranges older than that are not
    requested at all, because the endpoint cannot serve them.
    ``price_at_ms`` returns None for times outside the cache
    range or without a covering candle (never extrapolates)."""
    return CandleCache(start_ms, end_ms, interval="1m", now_ms=now_ms)


def new_5m_cache(start_ms: int, end_ms: int,
                 now_ms: int | None = None) -> CandleCache:
    """A ``CandleCache`` fixed to the 5m interval — the proxy grid
    validated against the 1m grid in :mod:`run_markout`."""
    return CandleCache(start_ms, end_ms, interval="5m", now_ms=now_ms)
