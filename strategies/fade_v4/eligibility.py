"""Eligibility screening for the fade_v4 paper book (batch 60).

Advances ledger experiment #4 (fade-the-loser). Batch 59's
``fade_v3`` fixed the window overlap and added the open-lot caps,
but found only ONE eligible wallet (winning-fortunes), 37 faded
trades, +$37.07 scratch — the fade thesis is still untested at
any meaningful sample size. The v4 delta is the UNIVERSE, not the
mechanics:

* WIDENED universe: 15 vaults + top-80 leaderboard wallets by
  30-day volume (same universe as ``slow_copy_v3``), 95 wallets
  total vs v3's 55. Batch 59's volume ranking left 21/40 wallets
  with zero screen fills; widening to 80 doubles the discovery
  surface for the dual gate.
* Same NON-OVERLAPPING windows as v3: the 90-day screen
  (2026-08-20 14:00 -> 2026-11-18 14:00 UTC) ENDS exactly when
  the sim window STARTS. The sim window is extended one day to
  2026-12-09 14:00 UTC (21 days) to use the full candle cache.
* Same DUAL GATE: bottom-decile 15min markout (15m candles) AND
  net-PnL-negative over 90 days, plus the >= 50 fills and
  median-hold >= 1h floors. Same half size ($500/trade), maker
  fees (0.015%/side), same 50-lot / 25%-share caps.

Mechanics are inherited unchanged from ``fade_v3`` (which
inherited the dir-based fill signing from ``fade_v2``): signs
come from ``dir`` first (side "A" is the ASK side — the user
sold — proven by the 383,998-fill ``startPosition`` replay in
batch 58); the regression test asserts a side-"A" "Close Long"
closes the fade lot. See CALIBRATION.md for the evidence.
"""

from strategies.fade_v2 import eligibility as elig2
from strategies.fade_v3 import eligibility as elig3

import json
import time

# Re-exported from fade_v2 / fade_v3 (same convention, same evidence).
DIR_SIGN = elig2.DIR_SIGN
fill_signed = elig2.fill_signed
parse_fill_dir = elig2.parse_fill_dir
spearman_rho = elig2.spearman_rho
fetch_fills_paged_budgeted = elig2.fetch_fills_paged_budgeted
fetch_5m_candles = elig2.fetch_5m_candles
fetch_15m_candles = elig3.fetch_15m_candles
FifteenMinutePriceIndex = elig3.FifteenMinutePriceIndex
screen_wallet_15m = elig3.screen_wallet_15m
screen_universe = elig3.screen_universe

# NON-OVERLAPPING windows, UTC. Verified with `date -d`:
#   2026-08-20 14:00 = 1787234400, 2026-11-18 14:00 = 1795010400,
#   2026-12-09 14:00 = 1796824800.
#   Screen is exactly 90 days: 1795010400 - 90*86400 = 1787234400.
SCREEN_START_MS = 1787234400000  # 2026-08-20 14:00:00 UTC
SCREEN_END_MS = 1795010400000    # 2026-11-18 14:00:00 UTC
SIM_START_MS = SCREEN_END_MS     # screen ends exactly at sim start
SIM_END_MS = 1796824800000       # 2026-12-09 14:00:00 UTC (21 days)

# Eligibility floors (unchanged from batch 57/58/59).
MIN_TRADES = 50            # minimum fills in the 90-day window
MIN_MEDIAN_HOLD_MS = 3600 * 1000  # minimum median round-trip hold: 1h
MARKOUT_MIN_FILLS = 10     # minimum scored fills for a markout to count
DECILE = 0.10              # bottom-decile cutoff for gate (a)

# Coins with candle coverage (markouts + the book's fill-touch rule).
CANDLE_COINS = ("BTC", "ETH", "HYPE")

# Markout horizons from 15m candles (unchanged from v3).
MARKOUT_HORIZON_MS = 900_000        # 15min (primary gate horizon)
MARKOUT_HORIZON_30M_MS = 1_800_000  # 30min (robustness)

# Universe (v4 delta): 15 vaults + top-80 leaderboard by month volume.
LEADERBOARD_N = 80

# Fill-fetch budget (same as fade_v2/v3).
FETCH_CHUNK_DAYS = 30
FETCH_MAX_CALLS_PER_WALLET = 120

# 15m candles are fetched a little past the screen end so the
# markouts of the last screen fills (which look 15-30min forward)
# can be scored. These are market prices, not sim fills; the gate
# never sees a sim-window fill.
CANDLE_FETCH_PAD_MS = 48 * 3600 * 1000  # 48h past the screen end

HYPERLIQUID_INFO_URL = "https://api.hyperliquid.xyz/info"


def post_info_curl(payload, timeout=60, retries=3):
    """POST one JSON payload to the Hyperliquid info API via curl.

    ``fade_loser_book.post_info`` (urllib) does NOT retry
    ``http.client.IncompleteRead`` — it only catches URLError /
    ConnectionError / TimeoutError — and this VM drops mid-read on
    moderately large responses (the 15m ``candleSnapshot`` reply
    is ~700KB; the leaderboard dump is ~39MB; both died in the
    first fade_v4 attempt, 2026-12-09). curl fetches the same
    ranges cleanly. Retries up to ``retries`` times with backoff.
    """
    import subprocess

    body = json.dumps(payload)
    last_exc = None
    for attempt in range(retries):
        try:
            proc = subprocess.run(
                ["curl", "-s", "-m", str(timeout), "-X", "POST",
                 HYPERLIQUID_INFO_URL,
                 "-H", "Content-Type: application/json",
                 "-d", body],
                capture_output=True, text=True, timeout=timeout + 15)
            if proc.returncode != 0:
                raise RuntimeError(
                    f"curl exited {proc.returncode}: "
                    f"{proc.stderr.strip()[:200]}")
            data = json.loads(proc.stdout)
            if data is None:
                # The info API returns literal JSON `null` for some
                # valid empty ranges (observed 2026-12-09 on a deeply
                # subdivided userFillsByTime range for a hyperactive
                # wallet) — that is "no fills / no bars", not an
                # error. A dict error body still raises below.
                return []
            if not isinstance(data, list):
                raise RuntimeError(
                    f"unexpected info-API shape: {str(data)[:200]}")
            return data
        except Exception as exc:  # noqa: BLE001 - retry, then raise
            last_exc = exc
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(
        f"fade_v4: info-API POST failed after {retries} attempts: "
        f"{last_exc!r}")


def fetch_15m_candles_curl(coin, start_ms, end_ms, sleep_s=0.5):
    """curl-transport twin of ``fade_v3.fetch_15m_candles``.

    Identical backwards paging (at most 5,000 bars per
    ``candleSnapshot`` call; loop ends at the history floor), but
    every page goes through :func:`post_info_curl`, so a dropped
    response is retried instead of killing the run.
    """
    out = []
    seen = set()
    end = end_ms
    while end > start_ms:
        lo = max(start_ms, end - 5000 * 900000)
        time.sleep(sleep_s)
        bars = post_info_curl({"type": "candleSnapshot", "req": {
            "coin": coin, "interval": "15m",
            "startTime": lo, "endTime": end}})
        if not bars:
            break
        first_t = None
        for b in bars:
            t = int(b["t"])
            if t not in seen:
                seen.add(t)
                out.append(b)
            if first_t is None or t < first_t:
                first_t = t
        if first_t is None or first_t >= end:
            break  # no progress: at the history floor
        end = first_t
    out.sort(key=lambda c: c["t"])
    return out


def fetch_5m_candles_curl(coin, start_ms, end_ms, sleep_s=0.5):
    """curl-transport twin of ``fade_v2.fetch_5m_candles``.

    Same backwards paging (5,000 bars per call, 300_000 ms bars),
    same history-floor stop, but every page goes through
    :func:`post_info_curl`.
    """
    out = []
    seen = set()
    end = end_ms
    while end > start_ms:
        lo = max(start_ms, end - 5000 * 300000)
        time.sleep(sleep_s)
        bars = post_info_curl({"type": "candleSnapshot", "req": {
            "coin": coin, "interval": "5m",
            "startTime": lo, "endTime": end}})
        if not bars:
            break
        first_t = None
        for b in bars:
            t = int(b["t"])
            if t not in seen:
                seen.add(t)
                out.append(b)
            if first_t is None or t < first_t:
                first_t = t
        if first_t is None or first_t >= end:
            break  # no progress: at the history floor
        end = first_t
    out.sort(key=lambda c: c["t"])
    return out


# -------------------------------------------------------------- fills ---


def fetch_user_fills_curl(user, sleep_s=0.5):
    """curl-transport twin of ``fade_loser_book.fetch_user_fills``.

    Plain ``userFills``: at most the most recent 2000 fills.
    Kept as a completeness cross-check for the time-paged fetch,
    not as the primary source (it truncates high-frequency
    wallets).
    """
    time.sleep(sleep_s)
    return post_info_curl({"type": "userFills", "user": user})


def fetch_fills_paged_budgeted_curl(
        user, start_ms, end_ms, chunk_days=30, sleep_s=0.5,
        max_calls=120):
    """curl-transport twin of ``fade_v2.fetch_fills_paged_budgeted``.

    Identical semantics — 30-day chunks, recursive subdivision of
    any chunk returning exactly 2,000 fills (down to 1h ranges,
    below which the chunk is recorded truncated), dedup by tid,
    ascending time order, ``meta`` with chunks / subdivisions /
    truncated_chunks / calls / budget_exceeded — but every
    ``userFillsByTime`` call goes through :func:`post_info_curl`.

    The urllib original is unusable on this VM for these responses
    (a ~375KB chunk dropped mid-read 3 consecutive times,
    2026-12-09, and the shared ``post_info`` does not retry
    ``IncompleteRead``), so the twin exists to keep the screen
    fetch alive at all. ``max_calls`` defaults to the v2/v3
    budget of 120.
    """
    meta = {"chunks": 0, "subdivisions": 0, "truncated_chunks": [],
            "calls": 0, "budget_exceeded": False}
    seen = {}
    chunk_ms = chunk_days * 24 * 3600 * 1000

    def _fetch_range(lo, hi):
        if meta["calls"] >= max_calls:
            meta["budget_exceeded"] = True
            return
        time.sleep(sleep_s)
        fills = post_info_curl(
            {"type": "userFillsByTime", "user": user,
             "startTime": lo, "endTime": hi})
        meta["calls"] += 1
        meta["chunks"] += 1
        if len(fills) >= 2000 and hi - lo > 3600 * 1000:
            meta["subdivisions"] += 1
            mid = (lo + hi) // 2
            _fetch_range(lo, mid)
            _fetch_range(mid, hi)
            return
        if len(fills) >= 2000:
            meta["truncated_chunks"].append((lo, hi, len(fills)))
        for f in fills:
            seen[f.get("tid", (f["coin"], f["time"], f["px"], f["sz"]))] = f

    lo = start_ms
    while lo < end_ms and not meta["budget_exceeded"]:
        hi = min(lo + chunk_ms, end_ms)
        _fetch_range(lo, hi)
        lo = hi

    fills = sorted(seen.values(), key=lambda f: f["time"])
    return fills, meta
