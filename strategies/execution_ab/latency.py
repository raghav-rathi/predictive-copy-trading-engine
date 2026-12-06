"""Latency measurement for this VM against the Hyperliquid public API.

Method: N timed REST POSTs to ``https://api.hyperliquid.xyz/info``
with body ``{"type": "allMids"}`` (a small, unauthenticated, cacheable
read — the same endpoint family the paper-copy tracker polls).
Each sample is a full request round trip measured with
``time.perf_counter()`` around ``urllib.request.urlopen``,
including TLS handshake on the first request of a fresh
connection (urllib opens a new connection per request, so
every sample includes connection setup — this is a
conservative, worst-case-per-request measure, not a
keep-alive one).

Statistics (min / median / p95 / mean / max) are computed by
:func:`summarize` from the raw samples with linear
interpolation (numpy percentile semantics), so the numbers
reported in BACKTEST.md are reproducible from the stored
samples.

WebSocket ack timing is NOT measured here. A stdlib-only WS
client would need a hand-rolled handshake + frame codec
(masking, ping/pong, fragmentation) against
``wss://api.hyperliquid.xyz/ws``; that is a separate unit of
work, and a half-built client would report numbers no one
should trust. REST-only measurement is reported honestly and
the WS-vs-REST ack comparison is deferred — see
:func:`websocket_ack_timing` and CALIBRATION.md.

This module MAY hit the network when its functions are called.
Unit tests must pass a fake ``post`` callable (or call
:func:`summarize` on fake samples) and never touch the network.
"""

from __future__ import annotations

import json
import time
import urllib.request
from dataclasses import dataclass, field

import numpy as np

INFO_URL = "https://api.hyperliquid.xyz/info"
ALL_MIDS_PAYLOAD = json.dumps({"type": "allMids"}).encode()

#: Why WS ack timing is deferred (see module docstring).
WS_ACK_DEFERRED_REASON = (
    "WebSocket ack timing is deferred: no websocket-client dependency "
    "is available and a hand-rolled stdlib WS client (handshake + "
    "frame codec with masking, ping/pong, fragmentation) against "
    "wss://api.hyperliquid.xyz/ws is out of scope for this unit. "
    "REST RTT is reported instead; WS-vs-REST ack comparison "
    "remains unmeasured."
)


@dataclass
class LatencySample:
    """One measurement run: raw RTT samples (ms) + summary stats."""

    samples_ms: list[float]
    n: int = 0
    stats: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.n:
            self.n = len(self.samples_ms)
        if not self.stats:
            self.stats = summarize(self.samples_ms)


def summarize(samples_ms: list[float]) -> dict:
    """Summary stats (ms) for a list of RTT samples. Pure function.

    p95 uses linear interpolation (numpy percentile default), so
    with n=10 it lands between the 9th and 10th sorted samples.
    """
    if not samples_ms:
        return {"count": 0, "min": 0.0, "median": 0.0, "p95": 0.0,
                "mean": 0.0, "max": 0.0}
    arr = np.asarray(samples_ms, dtype=float)
    return {
        "count": int(len(arr)),
        "min": float(arr.min()),
        "median": float(np.median(arr)),
        "p95": float(np.percentile(arr, 95)),
        "mean": float(arr.mean()),
        "max": float(arr.max()),
    }


def _post_all_mids(url: str = INFO_URL, timeout: float = 20.0) -> bytes:
    """One POST to the info endpoint; returns the raw response body."""
    req = urllib.request.Request(
        url, data=ALL_MIDS_PAYLOAD, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def measure_once(
    n: int = 10,
    timeout: float = 20.0,
    post=None,
) -> LatencySample:
    """Measure ``n`` REST POST round trips; returns raw samples + stats.

    ``post`` is an injectable ``(url, timeout) -> bytes`` callable
    (default :func:`_post_all_mids`); tests pass a fake. Each
    sample is timed with ``time.perf_counter()`` around the call.
    Raises the underlying exception if a request fails — callers
    that must not fail (e.g. the backtest runner) should catch it.
    """
    post = post or _post_all_mids
    samples: list[float] = []
    for _ in range(n):
        t0 = time.perf_counter()
        post(INFO_URL, timeout)
        samples.append((time.perf_counter() - t0) * 1000.0)
    return LatencySample(samples_ms=samples)


def websocket_ack_timing() -> dict:
    """WebSocket order-ack timing: NOT measured (deferred).

    Returns a dict stating the deferral and the reason, so
    callers and reports cannot mistake absence for a zero.
    """
    return {"measured": False, "reason": WS_ACK_DEFERRED_REASON}


def seven_day_plan() -> str:
    """Documented 7-day latency measurement plan (no script shipped).

    The plan is a cron-style schedule, not code: a daily run of
    ``measure_once(n=10)`` at several times of day, appended to a
    log, so the single-day snapshot in BACKTEST.md becomes a
    distribution over market regimes. See CALIBRATION.md.
    """
    return (
        "7-day latency plan (cron-style, manual or scheduled runs):\n"
        "  * 4 runs/day of measure_once(n=10) at 00:00, 06:00, 12:00, "
        "18:00 UTC, for 7 days (28 runs, 280 samples).\n"
        "  * Append each run's raw samples + summarize() output to a "
        "latency log (one JSON line per run, with UTC timestamp).\n"
        "  * After 7 days, report per-time-of-day median/p95 and the "
        "overall distribution; flag any run whose median exceeds "
        "2x the day-1 median as a regime change worth investigating.\n"
        "  * Re-run the WS-vs-REST ack comparison once a stdlib WS "
        "client (or an approved dependency) exists; until then the "
        "REST RTT is the only latency number this machine can quote."
    )
