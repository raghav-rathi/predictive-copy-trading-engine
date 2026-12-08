"""Latency measurement for this VM against the Hyperliquid public API.

Two halves:

REST RTT (same method as batch 57)
    N timed POSTs to ``https://api.hyperliquid.xyz/info`` with body
    ``{"type": "allMids"}``, ``time.perf_counter()`` around
    ``urllib.request.urlopen``. One fresh connection per request, so
    every sample includes TLS + connection setup — a conservative
    per-request measure.

WebSocket latency (NEW in v2 — batch 57 deferred this)
    A stdlib-only WebSocket client against ``wss://api.hyperliquid.xyz/ws``.
    No websocket-client / websockets dependency exists in this
    environment, so the client is hand-rolled: HTTP CONNECT through the
    egress proxy (when ``https_proxy`` is set — direct egress is
    blocked on this VM), TLS, the RFC 6455 Upgrade handshake with
    ``Sec-WebSocket-Accept`` validation, and a frame codec (client
    masking, ping/pong, fragmentation, 16/64-bit lengths).
    Subscribe-only: ``allMids`` + ``trades`` for BTC/ETH/HYPE.
    **No order is ever placed, and no order message is ever sent.**
    Measured, with ``time.perf_counter()`` (no clock involved):
    (i) time from subscribe to first message, (ii) time from
    subscribe to first trade message. And, with the server
    timestamps carried in the messages: (iii) the server-timestamp
    vs local-receipt delay distribution over ~60s of messages.

    (iii) comes with a caveat that is part of the result, not a
    footnote to hide: this VM's clock lags Hyperliquid's by
    ~0.5s (measured from the REST ``Date`` header, see
    :func:`measure_clock_skew`), so raw server-timestamp delays
    are negative by about that amount. The corrected delay is
    reported alongside the raw one, and the Date header's 1s
    granularity bounds the correction to roughly +/-0.5s — so
    the corrected median is "about zero, within measurement
    error", i.e. the feed is effectively real-time and the
    binding latency for this machine is the REST RTT, not WS
    propagation. A second caveat: ``allMids`` messages carry
    NO server timestamp (their ``data`` is just the mids map),
    so no delay can be computed for that channel at all — it
    is reported as unmeasured, not as zero. Only ``trades``
    messages carry an execution timestamp. A small tail of
    trades (a few percent) arrives 2–60s after its server
    timestamp; the median/p95 exclude that tail and it is
    reported separately.

This module MAY hit the network when its functions are called.
Unit tests use fake sockets / fake ``post`` callables and never
touch the network. Nothing is fetched at import time.
"""

from __future__ import annotations

import base64
import email.utils
import hashlib
import json
import os
import socket
import ssl
import struct
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

import numpy as np

INFO_URL = "https://api.hyperliquid.xyz/info"
ALL_MIDS_PAYLOAD = json.dumps({"type": "allMids"}).encode()

WS_HOST = "api.hyperliquid.xyz"
WS_PORT = 443
WS_PATH = "/ws"

#: RFC 6455 handshake GUID.
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

#: Subscriptions used for the latency probe. Read-only feeds.
WS_SUBSCRIPTIONS = (
    {"method": "subscribe", "subscription": {"type": "allMids"}},
    {"method": "subscribe", "subscription": {"type": "trades", "coin": "BTC"}},
    {"method": "subscribe", "subscription": {"type": "trades", "coin": "ETH"}},
    {"method": "subscribe", "subscription": {"type": "trades", "coin": "HYPE"}},
)


# ---------------------------------------------------------------------------
# Shared stats
# ---------------------------------------------------------------------------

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
    """Summary stats (ms) for a list of samples. Pure function.

    p95 uses linear interpolation (numpy percentile default).
    Empty input returns a zeroed dict, never an exception.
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


# ---------------------------------------------------------------------------
# REST RTT
# ---------------------------------------------------------------------------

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
    Raises the underlying exception if a request fails.
    """
    post = post or _post_all_mids
    samples: list[float] = []
    for _ in range(n):
        t0 = time.perf_counter()
        post(INFO_URL, timeout)
        samples.append((time.perf_counter() - t0) * 1000.0)
    return LatencySample(samples_ms=samples)


def measure_clock_skew(timeout: float = 20.0, opener=None) -> dict:
    """Estimate this VM's clock offset vs Hyperliquid's server clock.

    One POST to the info endpoint; compares the response ``Date``
    header (server clock, 1-second granularity) against local
    ``time.time()`` at the request midpoint. Positive skew means
    the server clock is ahead of the local clock.

    Returns {"skew_s", "server_date", "local_mid_s", "note"}.
    The 1s granularity of the Date header bounds the estimate to
    roughly +/-0.5s; the note says so. ``opener`` is an injectable
    ``(request, timeout) -> response`` for tests.
    """
    req = urllib.request.Request(
        INFO_URL, data=ALL_MIDS_PAYLOAD, headers={"Content-Type": "application/json"}
    )
    t0 = time.time()
    open_fn = opener or urllib.request.urlopen
    with open_fn(req, timeout=timeout) as resp:
        date_hdr = resp.headers.get("Date")
        resp.read()
    t1 = time.time()
    if not date_hdr:
        return {"skew_s": 0.0, "server_date": None, "local_mid_s": (t0 + t1) / 2.0,
                "note": "no Date header in response; skew unknown, assumed 0"}
    server_s = email.utils.parsedate_to_datetime(date_hdr).timestamp()
    mid = (t0 + t1) / 2.0
    return {
        "skew_s": float(server_s - mid),
        "server_date": date_hdr,
        "local_mid_s": mid,
        "note": "Date header has 1s granularity; skew estimate is +/-0.5s.",
    }


# ---------------------------------------------------------------------------
# WebSocket client (stdlib only, RFC 6455)
# ---------------------------------------------------------------------------

def _proxy_params():
    """Egress proxy from the environment, or None for a direct connection.

    This VM routes egress through an HTTP proxy (``https_proxy``);
    a direct TCP connect to api.hyperliquid.xyz:443 fails TLS
    (the endpoint answers plain HTTP). Returns
    (host, port, username, password) or None.
    """
    raw = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY") or \
        os.environ.get("all_proxy") or os.environ.get("ALL_PROXY")
    if not raw:
        return None
    pu = urllib.parse.urlparse(raw)
    if not pu.hostname:
        return None
    return (pu.hostname, pu.port or 3128, pu.username, pu.password)


def _connect_tcp_via_proxy(host: str, port: int, timeout: float,
                           proxy=None) -> socket.socket:
    """TCP connect to (host, port), via HTTP CONNECT when a proxy is set.

    ``proxy`` is the tuple from :func:`_proxy_params` (default: read
    the environment). Raises on CONNECT failure or timeout.
    """
    proxy = _proxy_params() if proxy is None else proxy
    if proxy is None:
        return socket.create_connection((host, port), timeout=timeout)
    p_host, p_port, p_user, p_pass = proxy
    sock = socket.create_connection((p_host, p_port), timeout=timeout)
    auth = ""
    if p_user is not None:
        creds = base64.b64encode(
            f"{p_user}:{p_pass or ''}".encode()).decode()
        auth = f"Proxy-Authorization: Basic {creds}\r\n"
    req = (f"CONNECT {host}:{port} HTTP/1.1\r\n"
           f"Host: {host}:{port}\r\n{auth}\r\n")
    sock.sendall(req.encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            sock.close()
            raise RuntimeError("proxy closed the connection during CONNECT")
        buf += chunk
    status_line = buf.split(b"\r\n", 1)[0].decode(errors="replace")
    if " 200 " not in status_line:
        sock.close()
        raise RuntimeError(f"CONNECT failed: {status_line}")
    return sock


def _read_http_headers(sock: socket.socket, buf: bytes, timeout: float = 15.0):
    """Read until the end of an HTTP header block. Returns (head, rest)."""
    sock.settimeout(timeout)
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            raise RuntimeError("connection closed while reading HTTP headers")
        buf += chunk
    head, rest = buf.split(b"\r\n\r\n", 1)
    return head.decode(errors="replace"), rest


def ws_handshake(sock: socket.socket, host: str = WS_HOST,
                 path: str = WS_PATH, key: bytes | None = None) -> bytes:
    """Perform the WS Upgrade handshake on an already-TLS socket.

    Sends the Upgrade request, validates the 101 status and the
    ``Sec-WebSocket-Accept`` value, and returns any bytes already
    read past the header block (the start of the first frame).
    ``key`` is injectable for tests; a random 16-byte key otherwise.
    """
    if key is None:
        key = os.urandom(16)
    b64key = base64.b64encode(key).decode()
    req = (f"GET {path} HTTP/1.1\r\nHost: {host}\r\n"
           "Upgrade: websocket\r\nConnection: Upgrade\r\n"
           f"Sec-WebSocket-Key: {b64key}\r\n"
           "Sec-WebSocket-Version: 13\r\n\r\n")
    sock.sendall(req.encode())
    head, rest = _read_http_headers(sock, b"")
    lines = head.split("\r\n")
    if " 101 " not in lines[0]:
        raise RuntimeError(f"WS handshake failed: {lines[0]}")
    expected = base64.b64encode(
        hashlib.sha1((b64key + WS_GUID).encode()).digest()).decode()
    if expected not in head:
        raise RuntimeError("WS handshake failed: bad Sec-WebSocket-Accept")
    return rest


def encode_frame(payload: bytes, opcode: int = 0x1, mask: bytes | None = None) -> bytes:
    """Encode one client WebSocket frame (FIN set, masked, no RSV).

    Pure function — unit-tested against socketpair round trips.
    ``mask`` is injectable for tests; random otherwise.
    """
    if mask is None:
        mask = os.urandom(4)
    header = bytes([0x80 | (opcode & 0x0F)])
    n = len(payload)
    if n < 126:
        header += bytes([0x80 | n])
    elif n < 65536:
        header += bytes([0x80 | 126]) + struct.pack(">H", n)
    else:
        header += bytes([0x80 | 127]) + struct.pack(">Q", n)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    return header + mask + masked


def _recv_exact(sock: socket.socket, n: int, buf: bytes) -> tuple[bytes, bytes]:
    """Read exactly n bytes, consuming from ``buf`` first."""
    while len(buf) < n:
        chunk = sock.recv(65536)
        if not chunk:
            raise RuntimeError("connection closed mid-frame")
        buf += chunk
    return buf[:n], buf[n:]


def recv_message(sock: socket.socket, buf: bytes) -> tuple[int, bytes, bytes]:
    """Receive one complete (possibly fragmented) WS message.

    Returns (opcode, payload, leftover buf). Answers pings with
    pongs automatically. Raises on a close frame or a closed
    connection. Server frames are unmasked per RFC 6455.
    """
    fragments: list[bytes] = []
    opcode = 0x1
    while True:
        hdr, buf = _recv_exact(sock, 2, buf)
        b0, b1 = hdr[0], hdr[1]
        fin = bool(b0 & 0x80)
        op = b0 & 0x0F
        masked = bool(b1 & 0x80)
        length = b1 & 0x7F
        if length == 126:
            ext, buf = _recv_exact(sock, 2, buf)
            length = struct.unpack(">H", ext)[0]
        elif length == 127:
            ext, buf = _recv_exact(sock, 8, buf)
            length = struct.unpack(">Q", ext)[0]
        if masked:  # server frames must not be masked; tolerate anyway
            mask_key, buf = _recv_exact(sock, 4, buf)
        else:
            mask_key = None
        payload, buf = _recv_exact(sock, length, buf)
        if mask_key is not None:
            payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        if op == 0x9:  # ping -> pong with the same payload
            sock.sendall(encode_frame(payload, opcode=0xA))
            continue
        if op == 0x8:  # close
            raise RuntimeError("server sent a close frame")
        if op != 0x0:
            opcode = op
        fragments.append(payload)
        if fin:
            return opcode, b"".join(fragments), buf


class WsClient:
    """Minimal subscribe-only WebSocket client for Hyperliquid.

    Connects (via the egress CONNECT proxy when configured),
    TLS-wraps, handshakes, and exposes :meth:`send_text` /
    :meth:`recv_message`. Never sends order messages — the only
    outbound payloads are the subscription requests passed to
    :meth:`subscribe`.
    """

    def __init__(self, host: str = WS_HOST, port: int = WS_PORT,
                 path: str = WS_PATH, timeout: float = 20.0):
        self.host = host
        self.port = port
        self.path = path
        self.timeout = timeout
        self.sock: socket.socket | None = None
        self.buf = b""

    def connect(self, proxy=None, context=None) -> None:
        """Open TCP (via proxy), TLS-wrap, and handshake."""
        raw = _connect_tcp_via_proxy(self.host, self.port, self.timeout, proxy=proxy)
        ctx = context or ssl.create_default_context()
        self.sock = ctx.wrap_socket(raw, server_hostname=self.host)
        self.buf = ws_handshake(self.sock, self.host, self.path)

    def send_text(self, text: str) -> None:
        assert self.sock is not None, "not connected"
        self.sock.sendall(encode_frame(text.encode()))

    def subscribe(self, subscriptions=WS_SUBSCRIPTIONS) -> None:
        """Send subscription requests only. No orders, ever."""
        for sub in subscriptions:
            self.send_text(json.dumps(sub))

    def recv_message(self) -> tuple[int, bytes]:
        assert self.sock is not None, "not connected"
        opcode, payload, self.buf = recv_message(self.sock, self.buf)
        return opcode, payload

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.sendall(encode_frame(b"", opcode=0x8))
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None


# ---------------------------------------------------------------------------
# WS latency measurement
# ---------------------------------------------------------------------------

def _server_time_ms(obj) -> float | None:
    """Extract the server timestamp (ms) from a parsed WS message.

    trades: data[0].time (execution time). allMids: the messages
    as observed carry NO ``time`` field (``data`` is just the
    mids map), so in practice this returns None for that channel
    and its delay is unmeasurable from server timestamps — if a
    ``time`` field were ever present it would be parsed. Returns
    None when the message carries no timestamp.
    """
    if not isinstance(obj, dict):
        return None
    channel = obj.get("channel")
    data = obj.get("data")
    if channel == "allMids" and isinstance(data, dict):
        t = data.get("time")
        return float(t) if isinstance(t, (int, float)) else None
    if channel == "trades" and isinstance(data, list) and data:
        first = data[0]
        if isinstance(first, dict):
            t = first.get("time")
            return float(t) if isinstance(t, (int, float)) else None
    return None


def measure_ws(duration_s: float = 60.0, coins=("BTC", "ETH", "HYPE"),
               client=None, clock_skew_fn=None) -> dict:
    """Measure WebSocket latency against wss://api.hyperliquid.xyz/ws.

    Subscribes to allMids + trades for ``coins`` (read-only feeds,
    no orders), then collects messages for ``duration_s`` seconds.

    Returns a dict with:
      - subscribe_to_first_message_ms / subscribe_to_first_trade_ms
        (perf_counter, no clock involved — the clean numbers),
      - messages_received, messages_with_timestamp,
      - delays_raw_ms: {all, trades, allMids} summary stats of
        (local receipt time - server timestamp); a channel with
        no timestamped messages is None, never zeroed (allMids
        messages carry no server timestamp, so in practice that
        channel is None),
      - delays_corrected_ms: same, after adding the measured clock
        skew (server ahead of local by skew_s),
      - clock_skew_s and its note,
      - error (only when the measurement failed; stats are zeroed).

    ``client`` is an injectable connected WsClient (tests); when
    None a real client is built and connected. ``clock_skew_fn``
    is an injectable skew measurer (tests); default
    :func:`measure_clock_skew`.
    """
    skew_fn = clock_skew_fn or measure_clock_skew
    skew = {"skew_s": 0.0, "note": "skew measurement skipped"}
    try:
        skew = skew_fn()
    except Exception as exc:  # noqa: BLE001 - skew is a correction, not fatal
        skew = {"skew_s": 0.0, "note": f"skew measurement failed: {exc!r}"}
    skew_s = float(skew.get("skew_s") or 0.0)

    own_client = client is None
    if own_client:
        client = WsClient()
    delays_all: list[float] = []
    delays_trades: list[float] = []
    delays_mids: list[float] = []
    n_msg = 0
    first_msg_ms = None
    first_trade_ms = None
    error = None
    try:
        if own_client:
            client.connect()
        t_sub = time.perf_counter()
        client.subscribe(
            [{"method": "subscribe", "subscription": {"type": "allMids"}}]
            + [{"method": "subscribe",
                "subscription": {"type": "trades", "coin": c}} for c in coins]
        )
        assert client.sock is not None
        client.sock.settimeout(duration_s + 15)
        t_end = time.time() + duration_s
        while time.time() < t_end:
            opcode, payload = client.recv_message()
            now_ms = time.time() * 1000.0
            n_msg += 1
            if first_msg_ms is None:
                first_msg_ms = (time.perf_counter() - t_sub) * 1000.0
            try:
                obj = json.loads(payload)
            except Exception:
                continue
            channel = obj.get("channel") if isinstance(obj, dict) else None
            if channel == "trades" and first_trade_ms is None:
                first_trade_ms = (time.perf_counter() - t_sub) * 1000.0
            ts = _server_time_ms(obj)
            if ts is None:
                continue
            delay = now_ms - ts
            delays_all.append(delay)
            if channel == "trades":
                delays_trades.append(delay)
            elif channel == "allMids":
                delays_mids.append(delay)
    except Exception as exc:  # noqa: BLE001 - report, don't crash the runner
        error = repr(exc)
    finally:
        if own_client:
            client.close()

    def _corrected(samples):
        return [x + skew_s * 1000.0 for x in samples]

    def _stats_or_none(samples):
        # A channel with no timestamped messages reports None,
        # never a zeroed dict — zero would read as "instant".
        return summarize(samples) if samples else None

    def _tail(samples, threshold_ms=2000.0):
        # The late-delivery tail: a few percent of trades arrive
        # seconds after their server timestamp. The median/p95
        # exclude it, so count it explicitly.
        over = [x for x in samples if x > threshold_ms]
        return {"count_over_2s": len(over),
                "total": len(samples),
                "max_ms": max(samples) if samples else None}

    return {
        "measured": error is None,
        "error": error,
        "subscribe_to_first_message_ms": first_msg_ms,
        "subscribe_to_first_trade_ms": first_trade_ms,
        "messages_received": n_msg,
        "messages_with_timestamp": len(delays_all),
        "clock_skew_s": skew_s,
        "clock_skew_note": skew.get("note", ""),
        "delays_raw_ms": {
            "all": _stats_or_none(delays_all),
            "trades": _stats_or_none(delays_trades),
            "allMids": _stats_or_none(delays_mids),
        },
        "delays_corrected_ms": {
            "all": _stats_or_none(_corrected(delays_all)),
            "trades": _stats_or_none(_corrected(delays_trades)),
            "allMids": _stats_or_none(_corrected(delays_mids)),
        },
        "tail_trades_raw": _tail(delays_trades),
        "tail_trades_corrected": _tail(_corrected(delays_trades)),
    }


def websocket_ack_timing() -> dict:
    """WebSocket order-ack timing: still NOT measured — by design.

    No order is ever placed from this machine (paper-first; the
    live executor stays unimplemented), so there is no order to
    ack. What v2 measures instead is the WS *feed* latency
    (subscribe -> first message, server-timestamp delays) via
    :func:`measure_ws`. Returns a dict stating the boundary.
    """
    return {
        "measured": False,
        "reason": (
            "Order-ack timing requires placing an order, which this "
            "engine never does (paper-first by design). WS *feed* "
            "latency is measured instead by measure_ws(); see "
            "CALIBRATION.md."
        ),
    }


def seven_day_plan() -> str:
    """Documented 7-day latency measurement plan (no script shipped).

    Extends batch 57's plan with the WS feed measurement:
    4 runs/day of ``measure_once(n=20)`` + one ``measure_ws(60)``
    at 00:00, 06:00, 12:00, 18:00 UTC, for 7 days; append each
    run's raw samples + stats to a latency log (one JSON line per
    run, with UTC timestamp); after 7 days report per-time-of-day
    median/p95 and flag any run whose median exceeds 2x the day-1
    median as a regime change worth investigating.
    """
    return (
        "7-day latency plan (cron-style, manual or scheduled runs):\n"
        "  * 4 runs/day of measure_once(n=20) + measure_ws(60) at "
        "00:00, 06:00, 12:00, 18:00 UTC, for 7 days (28 runs).\n"
        "  * Append each run's raw samples + summarize() output to a "
        "latency log (one JSON line per run, with UTC timestamp).\n"
        "  * After 7 days, report per-time-of-day median/p95 and the "
        "overall distribution; flag any run whose median exceeds "
        "2x the day-1 median as a regime change worth investigating."
    )
