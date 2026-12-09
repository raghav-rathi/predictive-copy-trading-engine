"""Transport resilience for markout_v2 (batch 60).

The Hyperliquid public endpoints are truncating large responses
under Python's urllib in this environment (2026-12-09):
``http.client.IncompleteRead`` on the 39 MB leaderboard file
(34 MB read), on ``userFills`` / ``userFillsByTime`` responses
(~700 KB), and on ~500 KB ``candleSnapshot`` responses. The
shared ``api_post`` (``strategies.markout_scorer.fetch``)
retries 429 / 5xx / connection drops, but ``IncompleteRead`` is
NOT in its retryable set — it escapes and kills the call.
Verified 2026-12-09: the SAME ``userFillsByTime`` request that
truncates under urllib completes in 1.3s via curl (HTTP 200,
437,897 bytes, 1,206 fills) — the truncation is in the urllib
path, not the server. The shared file is out of this unit's
scope (only new files under ``strategies/markout_v2/`` and
``strategies/slow_copy_v4/`` may be created), so this module
works around it at runtime, in this process only, without
modifying any shared file on disk:

1. :func:`curl_api_post` — the info endpoint via curl
   (subprocess, payload on stdin, no shell). :func:`install_shim`
   patches ``api_post`` in the ``markout_scorer.fetch`` and
   ``markout_universe.fetch`` module namespaces (and the
   re-export in ``markout_1m.fetch_1m``) with
   :func:`retrying_api_post`, which calls the curl transport
   with retries. The patch is process-local: it changes no
   file, affects no other process, and the unit tests never
   call the live endpoint.
2. :func:`build_universe_with_retries` — retries the live
   leaderboard download (via curl); if it still fails, falls
   back to a validated local copy of the same public static file
   (downloaded 2026-12-09 14:48 UTC, 47,858 rows — the same
   file, fetched the same day), clearly labelled in the
   results. The fallback is used ONLY when the live download
   fails after retries; a vault-only universe cannot answer
   the n >= 30 replication question.
3. Split-on-error fill fetching and a small-chunk candle cache
   (see below) stay as safety nets for any residual transport
   failures and for the 2,000-fill API cap.
"""

from __future__ import annotations

import bisect
import json
import os
import time

from strategies.markout_scorer import fetch as FS  # noqa: E402
from strategies.markout_universe import fetch as FU  # noqa: E402

SHIM_MAX_ATTEMPTS = 3
SHIM_BASE_DELAY_S = 2.0
UNIVERSE_MAX_ATTEMPTS = 2
CACHED_LEADERBOARD_PATH = "/tmp/fade_v4_cache/leaderboard.json"
CACHED_LEADERBOARD_MIN_ROWS = 40_000
INFO_URL = "https://api.hyperliquid.xyz/info"
CURL_TIMEOUT_S = 60  # per-request timeout for info-endpoint calls
CURL_PACE_S = 0.5  # polite pacing between calls (same as api_post)
PER_WALLET_BUDGET_S = 120  # max wall time spent fetching one wallet
# (a single bursty wallet — e.g. LB#11, tens of thousands of
# fills in burst hours — can otherwise eat the whole global
# timebox in cap-subdivision calls; the global deadline still
# caps the total run)

# Split-on-error fill fetching: the shared ``fetch_fills_paged``
# subdivides a chunk only when the response SUCCEEDS and hits the
# 2,000-fill cap. When the response TRUNCATES (IncompleteRead),
# the whole range is lost. This fetcher ALSO splits on transport
# errors, halving the range until responses are small enough to
# complete (small responses succeed; ~700 KB responses usually
# truncate today). Minimum chunk: 1h — below that a failure is
# recorded and the range is skipped, never retried forever.
FILLS_CAP = 2000
FILLS_MIN_CHUNK_MS = 3_600_000  # 1h
FILLS_MAX_CHUNKS_PER_WALLET = 512
# Small-chunk candle fetching: the shared CandleCache requests
# up to 4,900 candles per call (~500 KB — usually truncates
# today). This cache requests at most 1,000 candles per call
# (~100 KB — succeeds reliably) and splits a failed chunk in
# half once before giving up on that range.
CANDLES_PER_CHUNK = 1000
CANDLES_MIN_CHUNK_BARS = 250

_shim_installed = False


def curl_api_post(payload: dict, timeout_s: int = CURL_TIMEOUT_S) -> object:
    """POST one JSON payload to the Hyperliquid info endpoint via
    curl (subprocess, no shell).

    Why curl: Python's urllib/http.client truncates large
    responses in this environment (``IncompleteRead`` — e.g. a
    438 KB ``userFillsByTime`` response fails under urllib but
    completes in 1.3s via curl, verified 2026-12-09). The
    truncation is in the urllib path, not the server. The
    payload is passed on stdin (never a shell string), so no
    injection is possible. Raises on non-200 HTTP, timeout,
    curl failure, or bad JSON. Sleeps ``CURL_PACE_S`` after
    every call so bursts stay polite (same pacing as the shared
    ``api_post``).
    """
    import subprocess

    data = json.dumps(payload).encode()
    try:
        proc = subprocess.run(
            ["curl", "-s", "-S", "-m", str(timeout_s), "-X", "POST",
             INFO_URL, "-H", "Content-Type: application/json",
             "-H", "User-Agent: markout-v2-resilient/1.0",
             "--data-binary", "@-",
             "-w", "\n%{http_code}"],
            input=data, capture_output=True, timeout=timeout_s + 10)
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(f"curl timed out after {timeout_s}s") from exc
    except OSError as exc:
        raise ConnectionError(f"curl failed to run: {exc}") from exc
    time.sleep(CURL_PACE_S)
    out = proc.stdout.decode(errors="replace")
    body, _, code = out.rpartition("\n")
    if proc.returncode != 0:
        err = proc.stderr.decode(errors="replace").strip()
        raise ConnectionError(
            f"curl exit {proc.returncode}: {err[:200]}")
    try:
        http_code = int(code.strip())
    except ValueError:
        raise ValueError(f"curl returned no HTTP code: {out[:200]!r}")
    if http_code != 200:
        raise ValueError(f"HTTP {http_code}: {body[:200]!r}")
    try:
        return json.loads(body)
    except ValueError as exc:
        raise ValueError(f"bad JSON from {INFO_URL}: {exc}: "
                         f"{body[:200]!r}")


def retrying_api_post(payload: dict, max_attempts: int = SHIM_MAX_ATTEMPTS,
                      base_delay: float = SHIM_BASE_DELAY_S) -> object:
    """Call the info endpoint via curl, retrying transient
    failures (timeouts, connection errors, 429/5xx surfaced as
    ValueError with an HTTP code, truncated reads) with
    backoff. Raises the last error after ``max_attempts``
    attempts. This replaces the shared urllib ``api_post`` for
    this process (see :func:`install_shim`) — the shared
    function is not used, because it truncates large responses
    in this environment.
    """
    last: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return curl_api_post(payload)
        except Exception as exc:  # noqa: BLE001 - retried, then raised
            last = exc
            if attempt < max_attempts:
                time.sleep(base_delay * attempt)
    raise RuntimeError(
        f"retrying_api_post exhausted after {max_attempts} attempts, "
        f"last error: {last!r}") from last


def install_shim() -> list[str]:
    """Patch ``api_post`` in the scorer / universe / fetch_1m
    module namespaces to :func:`retrying_api_post` (process-local
    only). Returns the patched module names. Idempotent."""
    global _shim_installed
    if _shim_installed:
        return []
    patched = []
    for mod in (FS, FU):
        if getattr(mod, "api_post", None) is not retrying_api_post:
            mod.api_post = retrying_api_post
            patched.append(mod.__name__)
    try:
        from strategies.markout_1m import fetch_1m as F1  # noqa: E402
        if getattr(F1, "api_post", None) is not retrying_api_post:
            F1.api_post = retrying_api_post
            patched.append(F1.__name__)
    except Exception:  # noqa: BLE001 - fetch_1m import is best-effort
        pass
    _shim_installed = True
    return patched


def _validate_cached_rows(path: str) -> list | None:
    """Load and validate a cached leaderboard rows file: must be a
    JSON list of >= ``CACHED_LEADERBOARD_MIN_ROWS`` rows, every row
    a dict with a valid ``ethAddress``. Returns the rows, or None
    when the file is missing / malformed / too small."""
    try:
        with open(path) as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    rows = data if isinstance(data, list) else (
        data.get("leaderboardRows", []) if isinstance(data, dict) else [])
    rows = [r for r in rows if isinstance(r, dict)]
    if len(rows) < CACHED_LEADERBOARD_MIN_ROWS:
        return None
    if not all(FU.is_valid_address(str(r.get("ethAddress", "") or ""))
               for r in rows[:1000]):
        return None
    return rows


def fetch_leaderboard_rows_curl(url: str = FU.LEADERBOARD_URL,
                                timeout_s: int = 300) -> list:
    """GET the leaderboard JSON file via curl (the 39 MB file
    truncates under urllib in this environment; curl completes
    it). Returns its ``leaderboardRows`` (or the bare list when
    the file is already a list). Raises on curl failure, HTTP
    failure, or bad JSON — the caller records it and falls back.
    """
    import subprocess

    try:
        proc = subprocess.run(
            ["curl", "-s", "-S", "-m", str(timeout_s), url,
             "-H", "User-Agent: markout-v2-resilient/1.0",
             "-w", "\n%{http_code}"],
            capture_output=True, timeout=timeout_s + 10)
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(
            f"leaderboard curl timed out after {timeout_s}s") from exc
    except OSError as exc:
        raise ConnectionError(f"leaderboard curl failed: {exc}") from exc
    out = proc.stdout.decode(errors="replace")
    body, _, code = out.rpartition("\n")
    if proc.returncode != 0:
        err = proc.stderr.decode(errors="replace").strip()
        raise ConnectionError(
            f"leaderboard curl exit {proc.returncode}: {err[:200]}")
    try:
        http_code = int(code.strip())
    except ValueError:
        raise ValueError(f"leaderboard curl returned no HTTP code")
    if http_code != 200:
        raise ValueError(f"leaderboard HTTP {http_code}: {body[:200]!r}")
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise ValueError(f"bad leaderboard JSON: {exc}")
    rows = data if isinstance(data, list) else (
        data.get("leaderboardRows", []) if isinstance(data, dict) else [])
    return [r for r in rows if isinstance(r, dict)]


def build_universe_with_retries(
        top_leaderboard: int = FU.DEFAULT_TOP_LEADERBOARD,
        attempts: int = UNIVERSE_MAX_ATTEMPTS,
        cached_rows_path: str = CACHED_LEADERBOARD_PATH) -> dict:
    """Build the wallet universe with a resilient leaderboard step.

    Tries the live leaderboard download up to ``attempts`` times
    (first via the shared urllib path, then via curl — curl
    completes the 39 MB file where urllib truncates it). If the
    live download still fails, falls back to the validated cached
    rows file (same public static file, downloaded the same day)
    and labels the source in the returned dict
    (``leaderboard_source``). The vault list is always in-repo,
    so it never depends on the network.
    """
    last = None
    for attempt in range(1, attempts + 1):
        info = FU.build_universe(top_leaderboard=top_leaderboard)
        if info["leaderboard"]:
            info["leaderboard_source"] = "live"
            info["leaderboard_attempts"] = attempt
            return info
        last = info
        if attempt < attempts:
            time.sleep(15 * attempt)
    # Live urllib path failed: try curl (completes the 39 MB file).
    try:
        rows = fetch_leaderboard_rows_curl()
        if len(rows) >= CACHED_LEADERBOARD_MIN_ROWS:
            vaults = FU.load_vault_wallets()
            vault_addresses = {addr for _, addr in vaults}
            leaderboard = FU.rank_leaderboard_wallets(
                rows, top_n=top_leaderboard,
                exclude_addresses=vault_addresses)
            if leaderboard:
                out = dict(last) if last else {}
                out.update({
                    "vaults": vaults,
                    "leaderboard": leaderboard,
                    "universe": vaults + leaderboard,
                    "leaderboard_error": (
                        (last or {}).get("leaderboard_error")
                        or "live leaderboard download failed"),
                    "leaderboard_source": (
                        "live-via-curl "
                        f"({len(rows)} rows)"),
                    "leaderboard_attempts": attempts,
                })
                return out
    except Exception as exc:  # noqa: BLE001 - recorded, cache fallback
        last = dict(last) if last else {}
        last["leaderboard_error"] = (
            f"{last.get('leaderboard_error', '')} | curl: "
            f"{type(exc).__name__}: {exc}")
    rows = _validate_cached_rows(cached_rows_path)
    if rows is not None:
        vaults = FU.load_vault_wallets()
        vault_addresses = {addr for _, addr in vaults}
        leaderboard = FU.rank_leaderboard_wallets(
            rows, top_n=top_leaderboard,
            exclude_addresses=vault_addresses)
        out = dict(last) if last else {}
        out.update({
            "vaults": vaults,
            "leaderboard": leaderboard,
            "universe": vaults + leaderboard,
            "leaderboard_error": (
                (last or {}).get("leaderboard_error")
                or "live leaderboard download failed"),
            "leaderboard_source": (
                f"cache:{cached_rows_path} "
                f"(downloaded 2026-12-09 14:48 UTC, "
                f"{len(rows)} rows, validated)"),
            "leaderboard_attempts": attempts,
        })
        return out
    out = dict(last) if last else FU.build_universe(
        top_leaderboard=top_leaderboard)
    out["leaderboard_source"] = "live (failed; vault-only run)"
    out["leaderboard_attempts"] = attempts
    return out


def attempt_quality(results: dict) -> bool:
    """Data-quality bar for a markout_v2 attempt: the leaderboard
    must have been fetched (>= 40 wallets) and the two 10-day
    windows must hold a usable fill sample (>= 50,000 fills
    combined — batch 59 fetched 329,743 fills over 55 wallets
    in 3 days; a 95-wallet / 20-day run should clear this
    easily when the endpoint is healthy)."""
    universe = results.get("universe", {})
    fills = results.get("total_fills_w1", 0) + results.get("total_fills_w2", 0)
    return (universe.get("leaderboard_fetched", 0) >= 40
            and fills >= 50_000)


def attempt_score(results: dict) -> tuple:
    """Ranking key for attempts: (leaderboard wallets fetched,
    total fills). The best attempt is the one with the most
    universe coverage and the most fills."""
    universe = results.get("universe", {})
    fills = results.get("total_fills_w1", 0) + results.get("total_fills_w2", 0)
    return (universe.get("leaderboard_fetched", 0), fills)


def results_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "results.json")


# ------------------------------------------------- split-on-error fills ---


def _fill_key(fill: dict):
    tid = fill.get("tid")
    if tid is not None:
        return ("tid", str(tid))
    return ("raw", str(fill.get("coin", "")), str(fill.get("time", "")),
            str(fill.get("px", "")), str(fill.get("sz", "")))


def fetch_fills_resilient(address: str, start_ms: int, end_ms: int,
                          deadline: float | None = None) -> dict:
    """Every fill for ``address`` in [start_ms, end_ms) via
    ``userFillsByTime``, splitting ranges on BOTH the 2,000-fill
    cap and transport errors (IncompleteRead truncation).

    A range that truncates is halved and retried (each half's
    response is ~half the size) until the range is 1h wide, at
    which point the failure is recorded and the range skipped.
    Returns {"fills": [...], "meta": {...}} where fills are sorted
    ascending by time and deduplicated by ``tid``. ``meta``
    records chunks requested, cap subdivisions, error splits,
    truncated 1h ranges that still failed, per-range errors, and
    whether the timebox stopped the fetch early (``timed_out`` —
    partial fills are still returned and flagged, never silently
    treated as complete). Same shape as the shared
    ``fetch_fills_paged`` so callers can swap it in directly.
    """
    seen: dict = {}
    meta = {"chunks": 0, "subdivisions": 0, "error_splits": 0,
            "truncated_chunks": [], "errors": [], "timed_out": False}

    def _fetch_range(lo: int, hi: int) -> None:
        if meta["chunks"] >= FILLS_MAX_CHUNKS_PER_WALLET:
            meta["truncated_chunks"].append((lo, hi, "chunk budget"))
            return
        if deadline is not None and time.monotonic() > deadline:
            meta["timed_out"] = True
            return
        try:
            raw = retrying_api_post(
                {"type": "userFillsByTime", "user": address,
                 "startTime": int(lo), "endTime": int(hi)})
        except Exception as exc:  # noqa: BLE001 - split or record
            if hi - lo > FILLS_MIN_CHUNK_MS:
                meta["error_splits"] += 1
                mid = (lo + hi) // 2
                _fetch_range(lo, mid)
                _fetch_range(mid, hi)
                return
            meta["errors"].append(
                f"{FS.ms_to_iso(lo)}-{FS.ms_to_iso(hi)}: "
                f"{type(exc).__name__}: {exc}")
            meta["truncated_chunks"].append((lo, hi, "transport error"))
            return
        meta["chunks"] += 1
        fills = raw if isinstance(raw, list) else []
        fills = [f for f in fills if isinstance(f, dict)]
        if len(fills) >= FILLS_CAP and hi - lo > FILLS_MIN_CHUNK_MS:
            meta["subdivisions"] += 1
            mid = (lo + hi) // 2
            _fetch_range(lo, mid)
            _fetch_range(mid, hi)
            return
        if len(fills) >= FILLS_CAP:
            meta["truncated_chunks"].append((lo, hi, len(fills)))
        for f in fills:
            seen[_fill_key(f)] = f

    _CHUNK_MS = 10 * 24 * 3600 * 1000  # 10-day top-level chunks
    lo = start_ms
    while lo < end_ms:
        hi = min(lo + _CHUNK_MS, end_ms)
        _fetch_range(lo, hi)
        if meta["timed_out"]:
            break
        lo = hi
    fills = sorted(seen.values(),
                   key=lambda f: int(float(f.get("time", 0) or 0)))
    return {"fills": fills, "meta": meta}


def fetch_wallet_fills_resilient(address: str, start_ms: int, end_ms: int,
                                 deadline: float | None = None) -> dict:
    """Fetch one wallet's fills over [start_ms, end_ms).

    Returns {"fills": [...], "error": None | str, "meta": {...}}.
    ``error`` is only set when the whole fetch failed before any
    chunk ran; per-range failures live in ``meta["errors"]`` and
    the partial fill set is still returned.
    """
    try:
        res = fetch_fills_resilient(address, start_ms, end_ms, deadline)
    except Exception as exc:  # noqa: BLE001 - recorded, run continues
        return {"fills": [], "error": f"{type(exc).__name__}: {exc}",
                "meta": {"chunks": 0, "subdivisions": 0, "error_splits": 0,
                         "truncated_chunks": [], "errors": [],
                         "timed_out": False}}
    return {"fills": res["fills"], "error": None, "meta": res["meta"]}


def fetch_universe_fills_resilient(universe, start_ms: int, end_ms: int,
                                   deadline: float | None = None,
                                   progress=None) -> dict:
    """Fetch fills for every (label, address) in ``universe`` with
    split-on-error paging. Same return shape as the shared
    ``fetch_universe_fills``: {label: fetch result}. Stops
    starting new wallets when the timebox expires; wallets never
    started are recorded with ``error: "not_attempted (timebox)"``.
    One dead wallet never kills the run.
    """
    out = {}
    for label, address in universe:
        if deadline is not None and time.monotonic() > deadline:
            out[label] = {"fills": [], "error": "not_attempted (timebox)",
                          "meta": {"chunks": 0, "subdivisions": 0,
                                   "error_splits": 0, "truncated_chunks": [],
                                   "errors": [], "timed_out": True}}
            continue
        # Per-wallet wall-time cap on top of the global deadline:
        # a single bursty wallet (LB#11 burned 5+ min in one
        # attempt, 2026-12-09) must not eat the whole timebox.
        wallet_deadline = time.monotonic() + PER_WALLET_BUDGET_S
        if deadline is not None:
            wallet_deadline = min(deadline, wallet_deadline)
        res = fetch_wallet_fills_resilient(address, start_ms, end_ms,
                                           wallet_deadline)
        out[label] = res
        if progress is not None:
            progress(label, res)
    return out


# ------------------------------------------- small-chunk candle cache ---


class SmallChunkCandleCache:
    """Cached candle price lookup with small requests.

    Same interface and price semantics as the shared
    ``CandleCache`` (``price_at_ms(coin, t_ms)`` returns the close
    of the candle whose [T, T+interval) contains t_ms, None when
    no candle covers t_ms; ``fetch_errors`` per coin;
    ``coins_fetched()``), but each ``candleSnapshot`` request
    covers at most ``CANDLES_PER_CHUNK`` candles (~100 KB —
    succeeds where the shared 4,900-candle / ~500 KB requests
    truncate), and a failed chunk is split in half once before
    the range is recorded as failed. The fetch range is clamped
    to the servable window (now - 4,900 * interval), same as the
    shared cache — ranges the endpoint cannot serve are not
    requested at all.
    """

    def __init__(self, start_ms: int, end_ms: int,
                 interval: str = "1m", now_ms: int | None = None):
        if interval not in FS.INTERVAL_MS:
            raise ValueError(f"unknown interval {interval!r}")
        self.start_ms = start_ms
        self.end_ms = end_ms
        self.interval = interval
        self.interval_ms = FS.INTERVAL_MS[interval]
        now = now_ms if now_ms is not None else int(time.time() * 1000)
        self.servable_start_ms = max(
            start_ms, now - FS.RETENTION_CANDLES * self.interval_ms)
        self._candles: dict[str, list] = {}
        self._times: dict[str, list] = {}
        self._fetched: set[str] = set()
        self._failed: set[str] = set()
        self.fetch_errors: dict[str, str] = {}

    def _fetch_chunk(self, coin: str, lo: int, hi: int,
                     max_bars: int) -> list:
        """Fetch one candle chunk; on transport failure split it
        in half once (while the chunk still holds >=
        ``CANDLES_MIN_CHUNK_BARS`` bars) and retry the halves.
        Raises the last error when the range cannot be fetched."""
        try:
            return FS.fetch_candles(coin, lo, hi, interval=self.interval)
        except Exception as exc:  # noqa: BLE001 - split or raise
            span_bars = max(1, (hi - lo) // self.interval_ms)
            if span_bars >= 2 * CANDLES_MIN_CHUNK_BARS:
                mid = lo + (span_bars // 2) * self.interval_ms
                out = self._fetch_chunk(coin, lo, mid, max_bars)
                out += self._fetch_chunk(coin, mid, hi, max_bars)
                return out
            raise

    def _ensure_coin(self, coin: str) -> None:
        if coin in self._fetched or coin in self._failed:
            return
        chunk_ms = CANDLES_PER_CHUNK * self.interval_ms
        merged: list = []
        try:
            cursor = self.servable_start_ms
            while cursor < self.end_ms:
                chunk_end = min(cursor + chunk_ms, self.end_ms)
                merged.extend(
                    self._fetch_chunk(coin, cursor, chunk_end,
                                      CANDLES_PER_CHUNK))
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
            return None
        return candle["c"]

    def coins_fetched(self) -> list:
        return sorted(self._candles)
