"""Latency + clock-discipline measurement for forward-paper v2 (batch 60).

Batch 57 measured REST RTT (~437-480ms median) and batch 59 measured
WS subscribe -> first-message (106-257ms), but WS ORDER-ACK latency
was never measured, and batch 59 found the VM clock lags the server
by ~0.5s without re-checking it. This module measures, read-only,
no orders placed, no auth:

* REST RTT — POST ``{"type": "meta"}`` to the Hyperliquid info
  endpoint, 5 trials, median reported.
* WS subscribe -> first-message — minimal stdlib-only WebSocket
  client (``socket`` + ``ssl``; no ``websocket`` / ``websockets``
  dependency, so it runs anywhere). Subscribes to ``allMids`` and
  times send -> first frame, 3 trials.
* WS time-to-first-trade-message — same client, subscribes to
  ``trades`` for BTC and times send -> first data message on the
  trades channel (the subscription ack does not count). 3 trials.
  This is the closest public proxy for order-ack latency: it is the
  time from a WS request to the first market-data message the
  server pushes in response, on the same connection an order
  would use.
* Clock offset — the ``Date`` header on the info response,
  compared with local time, corrected by half the RTT
  (``server_time - (local_before + rtt/2)``). Positive means the
  server is ahead of the VM. Also the latest BTC 1h candle
  timestamp vs local time as a sanity check (should be < 1h old
  plus the offset).

All functions are pure measurement; the module has no effect on
any paper state. Network failures are reported as ``None`` with
an ``error`` string, never raised — a failed measurement is a
finding, not a crash.
"""

from __future__ import annotations

import base64
import json
import os
import socket
import ssl
import struct
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

INFO_URL = "https://api.hyperliquid.xyz/info"
WS_HOST = "api.hyperliquid.xyz"
WS_PORT = 443
WS_PATH = "/ws"
HTTP_TIMEOUT = 15
WS_TIMEOUT = 15
REST_TRIALS = 5
WS_TRIALS = 3


def _median(values: list[float]) -> float | None:
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return None
    n = len(vals)
    if n % 2:
        return vals[n // 2]
    return (vals[n // 2 - 1] + vals[n // 2]) / 2.0


# ---------------------------------------------------------------------------
# REST
# ---------------------------------------------------------------------------

def rest_rtt(payload: dict, timeout: int = HTTP_TIMEOUT,
             max_attempts: int = 3) -> dict:
    """One POST to the info endpoint: RTT + server Date header.

    Returns {"rtt_ms", "server_time_s", "clock_offset_s",
    "error"}. ``clock_offset_s`` is server-minus-local, corrected
    by half the RTT; positive means the server clock is ahead of
    this VM's clock. Retries IncompleteRead / disconnects /
    429-5xx with backoff (2s, 4s): the egress proxy truncates
    large responses intermittently (probed 2026-12-09: a 17KB
    ``meta`` body failed 5/5 on the first attempt set with
    IncompleteRead at varying byte counts, then a plain curl
    succeeded), so one failed attempt is not evidence the
    endpoint is down.
    """
    data = json.dumps(payload).encode()
    last_error: str | None = None
    for attempt in range(1, max_attempts + 1):
        req = urllib.request.Request(
            INFO_URL, data=data,
            headers={"Content-Type": "application/json",
                     "User-Agent": "forward-paper-v2/1.0"})
        t0 = time.monotonic()
        local_before = time.time()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read()
                date_hdr = resp.headers.get("Date")
                rtt_ms = (time.monotonic() - t0) * 1000.0
        except Exception as exc:  # noqa: BLE001 - retried, then reported
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < max_attempts:
                time.sleep(2 ** attempt)
                continue
            return {"rtt_ms": None, "server_time_s": None,
                    "clock_offset_s": None, "error": last_error}
        server_time = None
        offset = None
        if date_hdr:
            try:
                server_time = datetime.strptime(
                    date_hdr, "%a, %d %b %Y %H:%M:%S %Z").replace(
                        tzinfo=timezone.utc).timestamp()
                # Local time at the midpoint of the request.
                offset = server_time - (local_before + (rtt_ms / 1000.0) / 2.0)
            except (ValueError, OverflowError):
                server_time = None
                offset = None
        return {"rtt_ms": float(rtt_ms), "server_time_s": server_time,
                "clock_offset_s": offset, "error": None,
                "body_bytes": len(body), "attempts": attempt}
    return {"rtt_ms": None, "server_time_s": None,
            "clock_offset_s": None, "error": last_error}


def measure_rest(trials: int = REST_TRIALS) -> dict:
    """REST RTT over ``trials`` POSTs + clock offset per trial."""
    results = [rest_rtt({"type": "meta"}) for _ in range(trials)]
    rtts = [r["rtt_ms"] for r in results if r["rtt_ms"] is not None]
    offsets = [r["clock_offset_s"] for r in results
               if r["clock_offset_s"] is not None]
    return {
        "endpoint": INFO_URL,
        "trials": trials,
        "rtt_ms": {"values": [r["rtt_ms"] for r in results],
                   "median": _median(rtts),
                   "min": min(rtts) if rtts else None,
                   "max": max(rtts) if rtts else None},
        "clock_offset_s": {"values": offsets, "median": _median(offsets)},
        "errors": [r["error"] for r in results if r["error"]],
    }


def latest_candle_age_s(coin: str = "BTC") -> dict:
    """Age of the latest 1h candle vs local time (sanity check).

    ``candleSnapshot`` returns the most recent candles; the last
    bar's open timestamp should be < 1h old (plus clock offset).
    Returns {"coin", "last_bar_t", "age_s", "error"}.
    """
    payload = {"type": "candleSnapshot", "req": {
        "coin": coin, "interval": "1h",
        "startTime": int((time.time() - 7200) * 1000),
        "endTime": int(time.time() * 1000)}}
    res = rest_rtt(payload)
    if res["error"] is not None:
        return {"coin": coin, "last_bar_t": None, "age_s": None,
                "error": res["error"]}
    # Re-fetch the body properly (rest_rtt discards it).
    try:
        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            INFO_URL, data=data,
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
            candles = json.loads(resp.read())
    except Exception as exc:  # noqa: BLE001 - reported, not raised
        return {"coin": coin, "last_bar_t": None, "age_s": None,
                "error": f"{type(exc).__name__}: {exc}"}
    if not isinstance(candles, list) or not candles:
        return {"coin": coin, "last_bar_t": None, "age_s": None,
                "error": "empty candleSnapshot"}
    last_t = int(candles[-1].get("t", 0) or 0)
    return {"coin": coin, "last_bar_t": last_t,
            "last_bar_iso": datetime.fromtimestamp(
                last_t / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "age_s": float(time.time() - last_t / 1000.0),
            "error": None}


# ---------------------------------------------------------------------------
# Minimal WebSocket client (stdlib only)
# ---------------------------------------------------------------------------

class _WSClient:
    """A minimal RFC 6455 client: text frames, masked sends,
    fragmented receives, ping/pong. Enough for Hyperliquid's
    public WS; nothing else."""

    def __init__(self, host: str = WS_HOST, port: int = WS_PORT,
                 path: str = WS_PATH, timeout: int = WS_TIMEOUT):
        self.host = host
        self.port = port
        self.path = path
        self.timeout = timeout
        self.sock: socket.socket | None = None
        self._buf = b""

    def connect(self) -> None:
        # Egress goes through the HTTP proxy in HTTPS_PROXY
        # (CONNECT tunnel); a direct socket gets a plain-HTTP
        # answer and TLS fails with WRONG_VERSION_NUMBER. When
        # no proxy is configured, connect directly. Proxy
        # credentials are never logged.
        proxy_url = (os.environ.get("HTTPS_PROXY")
                     or os.environ.get("https_proxy") or "")
        raw: socket.socket
        if proxy_url:
            import urllib.parse
            parsed = urllib.parse.urlparse(proxy_url)
            proxy_host = parsed.hostname or ""
            proxy_port = parsed.port or 3128
            raw = socket.create_connection((proxy_host, proxy_port),
                                           timeout=self.timeout)
            connect_req = (
                f"CONNECT {self.host}:{self.port} HTTP/1.1\r\n"
                f"Host: {self.host}:{self.port}\r\n"
            )
            if parsed.username:
                creds = base64.b64encode(
                    f"{urllib.parse.unquote(parsed.username or '')}:"
                    f"{urllib.parse.unquote(parsed.password or '')}"
                    .encode()).decode()
                connect_req += f"Proxy-Authorization: Basic {creds}\r\n"
            connect_req += "\r\n"
            raw.sendall(connect_req.encode())
            resp = b""
            while b"\r\n\r\n" not in resp:
                chunk = raw.recv(4096)
                if not chunk:
                    raise ConnectionError(
                        "proxy CONNECT: connection closed")
                resp += chunk
            if b" 200 " not in resp.split(b"\r\n", 1)[0]:
                raise ConnectionError(
                    "proxy CONNECT failed: "
                    f"{resp.split(bytes([13]), 1)[0][:80]!r}")
        else:
            raw = socket.create_connection((self.host, self.port),
                                           timeout=self.timeout)
        ctx = ssl.create_default_context()
        self.sock = ctx.wrap_socket(raw, server_hostname=self.host)
        self.sock.settimeout(self.timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        handshake = (
            f"GET {self.path} HTTP/1.1\r\n"
            f"Host: {self.host}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(handshake.encode())
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("WS handshake: connection closed")
            resp += chunk
        if b"101" not in resp.split(b"\r\n", 1)[0]:
            raise ConnectionError(
                f"WS handshake failed: {resp.split(bchr(13), 1)[0]!r}")

    def send_text(self, text: str) -> None:
        payload = text.encode()
        mask = os.urandom(4)
        header = bytearray([0x81])
        n = len(payload)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", n)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", n)
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        assert self.sock is not None
        self.sock.sendall(bytes(header) + masked)

    def _read_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            assert self.sock is not None
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("WS: connection closed mid-frame")
            self._buf += chunk
        out, self._buf = self._buf[:n], self._buf[n:]
        return out

    def recv_message(self) -> str:
        """Read one complete text message (reassembling fragments)."""
        parts = []
        while True:
            b1, b2 = self._read_exact(2)
            fin = bool(b1 & 0x80)
            opcode = b1 & 0x0F
            masked = bool(b2 & 0x80)
            ln = b2 & 0x7F
            if ln == 126:
                ln = struct.unpack(">H", self._read_exact(2))[0]
            elif ln == 127:
                ln = struct.unpack(">Q", self._read_exact(8))[0]
            if masked:
                mask = self._read_exact(4)
            else:
                mask = None
            payload = self._read_exact(ln)
            if mask is not None:
                payload = bytes(b ^ mask[i % 4]
                                for i, b in enumerate(payload))
            if opcode == 0x9:  # ping -> pong
                self._send_pong(payload)
                continue
            if opcode == 0x8:  # close
                raise ConnectionError("WS: server closed the connection")
            if opcode in (0x1, 0x0):
                parts.append(payload)
                if fin:
                    return b"".join(parts).decode("utf-8", "replace")
            # Other opcodes (binary) are skipped, not errors.

    def _send_pong(self, payload: bytes) -> None:
        assert self.sock is not None
        header = bytearray([0x8A])
        n = len(payload)
        if n < 126:
            header.append(n)
        elif n < 65536:
            header.append(126)
            header += struct.pack(">H", n)
        else:
            header.append(127)
            header += struct.pack(">Q", n)
        self.sock.sendall(bytes(header) + payload)

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None


def _ws_subscribe_latency(subscription: dict, first_data_channel: str | None,
                          trials: int = WS_TRIALS) -> dict:
    """Time send -> first message (and, when ``first_data_channel``
    is given, send -> first data message on that channel).

    The subscription ack (``{"channel": "subscriptionResponse"}``)
    does not count as a data message.
    """
    first_msg_ms: list[float] = []
    first_data_ms: list[float] = []
    errors: list[str] = []
    for _ in range(trials):
        client = _WSClient()
        try:
            client.connect()
            t0 = time.monotonic()
            client.send_text(json.dumps(
                {"method": "subscribe", "subscription": subscription}))
            first = client.recv_message()
            first_msg_ms.append((time.monotonic() - t0) * 1000.0)
            if first_data_channel is not None:
                deadline = time.monotonic() + 10.0
                while time.monotonic() < deadline:
                    try:
                        msg = json.loads(first)
                    except ValueError:
                        msg = {}
                    if isinstance(msg, dict) and msg.get("channel") == first_data_channel:
                        first_data_ms.append((time.monotonic() - t0) * 1000.0)
                        break
                    first = client.recv_message()
                else:
                    errors.append("no data message within 10s")
        except Exception as exc:  # noqa: BLE001 - reported, not raised
            errors.append(f"{type(exc).__name__}: {exc}")
        finally:
            client.close()
    return {
        "subscription": subscription,
        "trials": trials,
        "first_message_ms": {"values": first_msg_ms,
                             "median": _median(first_msg_ms)},
        "first_data_ms": ({"values": first_data_ms,
                           "median": _median(first_data_ms)}
                          if first_data_channel is not None else None),
        "errors": errors,
    }


def measure_ws(trials: int = WS_TRIALS) -> dict:
    """WS subscribe -> first-message (allMids) + time-to-first-trade
    (BTC trades channel)."""
    return {
        "endpoint": f"wss://{WS_HOST}{WS_PATH}",
        "all_mids": _ws_subscribe_latency({"type": "allMids"}, None,
                                          trials=trials),
        "btc_trades": _ws_subscribe_latency(
            {"type": "trades", "coin": "BTC"}, "trades", trials=trials),
    }


def measure_all(rest_trials: int = REST_TRIALS,
                ws_trials: int = WS_TRIALS) -> dict:
    """Full latency + clock report (REST, WS, candle age)."""
    measured_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rest = measure_rest(trials=rest_trials)
    ws = measure_ws(trials=ws_trials)
    candle = latest_candle_age_s("BTC")
    offset_med = rest["clock_offset_s"]["median"]
    n_off = len(rest["clock_offset_s"]["values"])
    if offset_med is None:
        verdict = "clock offset could not be measured"
    elif offset_med > 0.2:
        verdict = (f"VM clock lags the Hyperliquid server by "
                   f"~{offset_med:.2f}s (Date-header resolution is 1s, "
                   f"n={n_off} successful sample(s) — treat as "
                   f"order-of-magnitude, not precise)")
    elif offset_med < -0.2:
        verdict = (f"VM clock is ahead of the Hyperliquid server by "
                   f"~{abs(offset_med):.2f}s (Date-header resolution "
                   f"is 1s, n={n_off})")
    else:
        verdict = "VM clock within 0.2s of the Hyperliquid server"
    return {
        "measured_at_utc": measured_at,
        "rest": rest,
        "ws": ws,
        "latest_btc_1h_candle": candle,
        "clock_offset_s_median": offset_med,
        "clock_verdict": verdict,
    }
