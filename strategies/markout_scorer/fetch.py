"""Live Hyperliquid fetching for the markout scorer (batch 57).

Replication of Zhai, "Public Trader Identity: Adverse Selection and
Return Predictability" (Baruch, Aug 2026),
https://arxiv.org/pdf/2608.04373v2.pdf — wallets ranked by
notional-weighted markout of aggressive orders retain their ranking
across adjacent 10-day windows.

Public REST only, no auth. Two endpoints:

* ``userFills`` — the wallet's most recent fills. **Cap: the API
  returns at most the 2,000 most recent fills.** A wallet that traded
  more than 2,000 times since the window start has its early window
  truncated; :func:`fetch_wallet_fills` reports the earliest fill
  time seen so the caller can flag truncated coverage. Window
  filtering is done client-side.
* ``candleSnapshot`` — candles, used as the markout price source
  (the close of the candle containing t + horizon). Retention is
  the binding constraint: the endpoint serves only the most recent
  ~5,000 candles per interval (probed 2026-12-06), so 1m candles
  reach back only ~3.5 days, 5m ~17 days, 15m ~52 days. The
  scorer therefore uses 1m candles for the 60s horizon, 5m for
  the 10min horizon, and 15m for a 15min robustness horizon, and
  reports coverage (fills with a covering price) for every
  horizon — a horizon whose price grid does not cover a window
  is reported as missing, never silently extrapolated. Public
  REST 1m candles cannot resolve 10s markouts — see ``markout.py``
  and CALIBRATION.md; no 10s number is ever reported from live data.

Polite fetching: ~0.5s between calls, up to 3 attempts on
429 / 5xx / RemoteDisconnected with exponential backoff, then the
failure is recorded and the run continues with the wallets that
did fetch.
"""

from __future__ import annotations

import bisect
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

INFO_URL = "https://api.hyperliquid.xyz/info"
INTERVAL_MS = {"1m": 60_000, "5m": 300_000, "15m": 900_000}
# The info endpoint serves only the most recent ~5,000 candles per
# interval (probed 2026-12-06: a wide 1m request returned exactly
# 5,000 candles, 2026-12-03T02:41Z -> 2026-12-06T14:00Z; 5m the
# same count from 2026-11-19; 15m the full window, 1,921 candles).
# Requests for ranges older than that return []. Fetch in chunks of
# at most RETENTION_CANDLES candles and clamp the fetch range to the
# servable window so no calls are wasted on ranges the endpoint
# cannot serve.
MAX_CANDLES_PER_REQUEST = 5_000
RETENTION_CANDLES = 4_900  # safety margin under the ~5,000 cap
HTTP_TIMEOUT = 30
PACE_S = 0.5  # polite pacing between API calls
MAX_ATTEMPTS = 3
USER_FILLS_CAP = 2000  # documented API cap on userFills

# Two adjacent 10-day windows ending 2026-12-06 14:00 UTC.
W1_START_MS = 1794837600000  # 2026-11-16 14:00 UTC
W1_END_MS = 1795701600000    # 2026-11-26 14:00 UTC
W2_START_MS = W1_END_MS
W2_END_MS = 1796565600000    # 2026-12-06 14:00 UTC

WINDOW_LABELS = {"W1": (W1_START_MS, W1_END_MS), "W2": (W2_START_MS, W2_END_MS)}

# Public vault addresses, verbatim from
# ~/workspace/copy-trading/paper_targets.json (read-only here).
WALLETS = [
    ("Aaroh", "0x094833499583333b4294e61eb8efc20fcda97eb9"),
    ("GeorgV Copytrading", "0xa1222c3590709cd9bce80ae04c2fd07e89e8ab2a"),
    ("Queen [Bee]", "0x84054445bbc09d8cffc6e9c756b1c7d308e5039d"),
    ("Kairos Fi", "0xa2ec76b6464bcbd771f11b769d40055176a6e4a3"),
    ("AIQuantPulse", "0x8231fdf9997c003a267374b45fb25c0455aa1dcb"),
    ("V3 momentum", "0xd21fdb5f5e167c5a05aa6a544fa9afc313bb2454"),
    ("songer1993.hl", "0x3aa21f7f7d541454624bcea605ff5e704551cd00"),
    ("winning-fortunes", "0x00ae7dc3e9796260506afe8fdb0598c281f10776"),
    ("Apex Strategy", "0x817db4e64c444520c87e82484469a42cd47be38a"),
    ("pakhom", "0x2837c128734ade71c55085cbe556699f064ea4a4"),
    ("Aquila Chrysaetos", "0x50e2fe552727a4b8692c192b4f96d1a6b0d44394"),
    ("Vapor Vault", "0xa8a05f0c347eeece9b2581f33aa849ec8569a0ac"),
    ("Black Ops", "0x49a648936441b22f28f069d3c088928682b277ae"),
    ("Ultron", "0x45e7014f092c5f9c39482caec131346f13ac5e73"),
    ("69 Jump Street", "0xa844d7ac9fa3424c4fd38a25baa23e460ec3e802"),
]


def ms_to_iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def api_post(payload: dict, max_attempts: int = MAX_ATTEMPTS) -> object:
    """POST one JSON payload to the Hyperliquid info endpoint.

    Retries 429 / 5xx / connection drops with exponential backoff
    (2s, 4s). Raises the last error after ``max_attempts`` attempts.
    Sleeps PACE_S after every call so bursts stay polite.
    """
    data = json.dumps(payload).encode()
    last: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            req = urllib.request.Request(
                INFO_URL,
                data=data,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "markout-scorer/1.0",
                },
            )
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
                body = resp.read().decode()
            time.sleep(PACE_S)
            return json.loads(body)
        except urllib.error.HTTPError as exc:
            last = exc
            retryable = exc.code in (429, 500, 502, 503, 504)
            if retryable and attempt < max_attempts:
                time.sleep(2 ** attempt)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last = exc
            if attempt < max_attempts:
                time.sleep(2 ** attempt)
                continue
            raise
    raise RuntimeError(f"api_post unreachable, last error: {last!r}")


def fill_time_ms(fill: dict) -> int:
    try:
        return int(float(fill.get("time", 0) or 0))
    except (TypeError, ValueError):
        return 0


def fetch_wallet_fills(address: str) -> dict:
    """Fetch one wallet's recent fills via ``userFills``.

    Returns ``{"fills": [...], "error": None | str,
    "earliest_ms": int | None, "truncated": bool}``. ``truncated``
    is True when the response hit the 2,000-fill cap AND the
    earliest fill is after W1 start — i.e. W1 coverage is
    incomplete for this wallet. Failures are recorded, never raised,
    so one dead wallet cannot kill the run.
    """
    try:
        raw = api_post({"type": "userFills", "user": address})
    except Exception as exc:  # noqa: BLE001 - recorded, run continues
        return {"fills": [], "error": f"{type(exc).__name__}: {exc}",
                "earliest_ms": None, "truncated": False}
    fills = raw if isinstance(raw, list) else []
    fills = [f for f in fills if isinstance(f, dict)]
    fills.sort(key=fill_time_ms)
    times = [fill_time_ms(f) for f in fills if fill_time_ms(f) > 0]
    earliest = min(times) if times else None
    truncated = bool(
        len(fills) >= USER_FILLS_CAP
        and earliest is not None
        and earliest > W1_START_MS
    )
    return {"fills": fills, "error": None,
            "earliest_ms": earliest, "truncated": truncated}


def fetch_all_wallets(wallets=None) -> dict:
    """Fetch fills for every wallet. Returns {label: fetch result}."""
    out = {}
    for label, address in (wallets if wallets is not None else WALLETS):
        out[label] = fetch_wallet_fills(address)
    return out


def filter_fills_window(fills: list, start_ms: int, end_ms: int) -> list:
    """Fills with start_ms <= time < end_ms (client-side filter)."""
    return [f for f in fills if start_ms <= fill_time_ms(f) < end_ms]


def fetch_candles(coin: str, start_ms: int, end_ms: int,
                  interval: str = "1m") -> list:
    """1m (or given-interval) candles for a coin, normalized to dicts
    with T/o/h/l/c as floats, sorted by T. Empty list on bad payload."""
    raw = api_post({"type": "candleSnapshot",
                    "req": {"coin": coin, "interval": interval,
                            "startTime": int(start_ms),
                            "endTime": int(end_ms)}})
    out = []
    if not isinstance(raw, list):
        return out
    for c in raw:
        if not isinstance(c, dict):
            continue
        try:
            t = int(float(c.get("T", c.get("t", 0)) or 0))
            cl = float(c.get("c", 0) or 0)
            o = float(c.get("o", 0) or 0)
            h = float(c.get("h", 0) or 0)
            lo = float(c.get("l", 0) or 0)
        except (TypeError, ValueError):
            continue
        if t <= 0 or cl <= 0:
            continue
        out.append({"T": t, "o": o, "h": h, "l": lo, "c": cl})
    out.sort(key=lambda c: c["T"])
    return out


class CandleCache:
    """Cached candle price lookup: close of the candle containing t.

    One fetch per coin over the whole [start_ms, end_ms] range,
    split into chunks of at most RETENTION_CANDLES candles (the
    endpoint caps a response at ~5,000 candles). The fetch range is
    clamped to the servable window — the endpoint only holds the
    most recent ~5,000 candles per interval, so ranges older than
    ``now - RETENTION_CANDLES * interval`` return [] and are not
    requested at all. ``price_at_ms`` returns None when no candle
    covers t (e.g. the coin's history does not reach that far back,
    or the interval's retention does not reach t).

    ``now_ms`` is injectable for tests; pass None to use wall clock.
    """

    def __init__(self, start_ms: int, end_ms: int,
                 interval: str = "1m", now_ms: int | None = None):
        if interval not in INTERVAL_MS:
            raise ValueError(f"unknown interval {interval!r}")
        self.start_ms = start_ms
        self.end_ms = end_ms
        self.interval = interval
        self.interval_ms = INTERVAL_MS[interval]
        now = now_ms if now_ms is not None else int(time.time() * 1000)
        # Earliest time the endpoint can serve for this interval.
        self.servable_start_ms = max(
            start_ms, now - RETENTION_CANDLES * self.interval_ms)
        self._candles: dict[str, list] = {}   # coin -> sorted candle dicts
        self._times: dict[str, list] = {}     # coin -> sorted T list
        self._fetched: set[str] = set()
        self._failed: set[str] = set()
        self.fetch_errors: dict[str, str] = {}

    def _ensure_coin(self, coin: str) -> None:
        if coin in self._fetched or coin in self._failed:
            return
        chunk_ms = RETENTION_CANDLES * self.interval_ms
        merged: list = []
        try:
            cursor = self.servable_start_ms
            while cursor < self.end_ms:
                chunk_end = min(cursor + chunk_ms, self.end_ms)
                chunk = fetch_candles(coin, cursor, chunk_end,
                                      interval=self.interval)
                merged.extend(chunk)
                cursor = chunk_end
        except Exception as exc:  # noqa: BLE001 - recorded, price is None
            self.fetch_errors[coin] = f"{type(exc).__name__}: {exc}"
            self._failed.add(coin)
            return
        seen = set()
        deduped = []
        for c in sorted(merged, key=lambda c: c["T"]):
            if c["T"] not in seen:
                deduped.append(c)
                seen.add(c["T"])
        self._candles[coin] = deduped
        self._times[coin] = [c["T"] for c in deduped]
        self._fetched.add(coin)

    def price_at_ms(self, coin: str, t_ms: int) -> float | None:
        """Close of the candle whose [T, T+interval) contains t_ms."""
        if t_ms < self.start_ms or t_ms > self.end_ms:
            return None
        self._ensure_coin(coin)
        times = self._times.get(coin)
        if not times:
            return None
        idx = bisect.bisect_right(times, t_ms) - 1
        if idx < 0:
            return None
        candle = self._candles[coin][idx]
        if t_ms - candle["T"] >= self.interval_ms:
            # t falls after this candle ended and the next candle is
            # missing (gap) — do not silently use a stale price.
            return None
        return candle["c"]

    def coins_fetched(self) -> list:
        return sorted(self._candles)
