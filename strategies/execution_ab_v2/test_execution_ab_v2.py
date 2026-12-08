"""Unit tests for execution_ab_v2 (batch 59).

Self-contained: synthetic data only, no network, no real candle
files. Network-touching functions are tested through injected
fakes (fake ``post`` / fake opener / socketpair WS server /
fake WS client). Safe to run with HOME pointed at an empty dir.

Pandas-3 safety: no string-vs-NaN comparisons anywhere; NaN
is guarded explicitly where it can appear.
"""

import hashlib
import json
import math
import os
import socket
import struct
import sys
import threading
import time
import unittest
from base64 import b64encode
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.backtest import BacktestResult, run_backtest
from strategies.base import RiskConfig
from strategies.execution_ab_v2 import ab, latency
from strategies.execution_ab_v2.cost_models import (
    ALL_MODELS,
    COST_MODELS,
    MAKER_HAIRCUT,
    MAKER_HAIRCUT_2BP,
    MAKER_NAIVE,
    SENSITIVITY_MODEL,
    TAKER,
    with_costs,
)


# ---------------------------------------------------------------------------
# cost models
# ---------------------------------------------------------------------------

class TestCostModels(unittest.TestCase):
    def test_round_trips(self):
        self.assertAlmostEqual(TAKER.round_trip_bp, 11.0)
        self.assertAlmostEqual(MAKER_NAIVE.round_trip_bp, 3.0)
        self.assertAlmostEqual(MAKER_HAIRCUT.round_trip_bp, 9.0)
        self.assertAlmostEqual(MAKER_HAIRCUT_2BP.round_trip_bp, 7.0)

    def test_per_side(self):
        self.assertAlmostEqual(TAKER.per_side_bp, 5.5)
        self.assertAlmostEqual(MAKER_HAIRCUT.per_side_bp, 4.5)

    def test_all_models_distinct_names(self):
        names = [m.name for m in ALL_MODELS]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual([m.name for m in COST_MODELS],
                         ["taker", "maker_naive", "maker_haircut"])
        self.assertIs(SENSITIVITY_MODEL, MAKER_HAIRCUT_2BP)

    def test_with_costs_only_overrides_fees(self):
        base = RiskConfig(
            fee_rate=0.00045, slippage_rate=0.0001, stop_atr_mult=2.0,
            risk_frac=0.01, max_leverage=3.0, target_atr_mult=3.0,
        )
        out = with_costs(base, MAKER_HAIRCUT)
        self.assertEqual(out.fee_rate, 0.00015)
        self.assertEqual(out.slippage_rate, 0.0003)
        # every other field byte-identical
        self.assertEqual(out.stop_atr_mult, base.stop_atr_mult)
        self.assertEqual(out.risk_frac, base.risk_frac)
        self.assertEqual(out.max_leverage, base.max_leverage)
        self.assertEqual(out.target_atr_mult, base.target_atr_mult)
        # base untouched
        self.assertEqual(base.fee_rate, 0.00045)


# ---------------------------------------------------------------------------
# latency: summarize / REST / clock skew
# ---------------------------------------------------------------------------

class TestSummarize(unittest.TestCase):
    def test_empty(self):
        st = latency.summarize([])
        self.assertEqual(st["count"], 0)
        self.assertEqual(st["median"], 0.0)

    def test_known_values(self):
        st = latency.summarize([100.0, 200.0, 300.0, 400.0])
        self.assertEqual(st["count"], 4)
        self.assertAlmostEqual(st["min"], 100.0)
        self.assertAlmostEqual(st["median"], 250.0)
        self.assertAlmostEqual(st["mean"], 250.0)
        self.assertAlmostEqual(st["max"], 400.0)
        # numpy percentile linear interpolation, p95 of 4 samples
        self.assertAlmostEqual(st["p95"], float(np.percentile([100, 200, 300, 400], 95)))

    def test_single_sample(self):
        st = latency.summarize([42.0])
        self.assertEqual(st["median"], 42.0)
        self.assertEqual(st["p95"], 42.0)


class TestMeasureOnce(unittest.TestCase):
    def test_fake_post(self):
        calls = []

        def fake_post(url, timeout):
            calls.append((url, timeout))
            return b"{}"

        sample = latency.measure_once(n=5, post=fake_post)
        self.assertEqual(sample.n, 5)
        self.assertEqual(len(sample.samples_ms), 5)
        self.assertEqual(len(calls), 5)
        self.assertTrue(all(s >= 0.0 for s in sample.samples_ms))
        self.assertEqual(sample.stats["count"], 5)

    def test_post_failure_propagates(self):
        def boom(url, timeout):
            raise ConnectionError("down")

        with self.assertRaises(ConnectionError):
            latency.measure_once(n=3, post=boom)


class _FakeResponse:
    def __init__(self, headers):
        self.headers = headers

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return b"{}"


class TestClockSkew(unittest.TestCase):
    def test_date_header_parsed(self):
        # Server clock 0.5s ahead of local mid-request time.
        def fake_opener(req, timeout):
            hdr = {"Date": "Tue, 08 Dec 2026 14:20:00 GMT"}
            return _FakeResponse(hdr)

        # Freeze local time around the server date.
        import email.utils
        server_s = email.utils.parsedate_to_datetime(
            "Tue, 08 Dec 2026 14:20:00 GMT").timestamp()
        real_time = time.time
        try:
            time.time = lambda: server_s - 0.5  # local lags by 0.5s
            out = latency.measure_clock_skew(opener=fake_opener)
        finally:
            time.time = real_time
        self.assertAlmostEqual(out["skew_s"], 0.5, places=6)
        self.assertIn("1s granularity", out["note"])

    def test_no_date_header(self):
        out = latency.measure_clock_skew(opener=lambda r, timeout: _FakeResponse({}))
        self.assertEqual(out["skew_s"], 0.0)
        self.assertIsNone(out["server_date"])


# ---------------------------------------------------------------------------
# latency: WS frame codec over socketpair (no network)
# ---------------------------------------------------------------------------

def _server_frame(payload: bytes, opcode: int = 0x1, fin: bool = True) -> bytes:
    """Build one unmasked server frame (tests only)."""
    header = bytes([(0x80 if fin else 0x00) | opcode])
    n = len(payload)
    if n < 126:
        header += bytes([n])
    elif n < 65536:
        header += bytes([126]) + struct.pack(">H", n)
    else:
        header += bytes([127]) + struct.pack(">Q", n)
    return header + payload


class TestWsCodec(unittest.TestCase):
    def test_encode_frame_round_trip(self):
        # Client frame is masked; decode it by hand and compare.
        payload = b'{"method":"subscribe"}'
        frame = latency.encode_frame(payload, mask=b"\x01\x02\x03\x04")
        self.assertEqual(frame[0], 0x81)  # FIN + text
        self.assertEqual(frame[1], 0x80 | len(payload))
        self.assertEqual(frame[2:6], b"\x01\x02\x03\x04")
        masked = frame[6:]
        unmasked = bytes(b ^ b"\x01\x02\x03\x04"[i % 4] for i, b in enumerate(masked))
        self.assertEqual(unmasked, payload)

    def test_encode_frame_extended_length(self):
        payload = b"x" * 300
        frame = latency.encode_frame(payload)
        self.assertEqual(frame[1] & 0x7F, 126)
        self.assertEqual(struct.unpack(">H", frame[2:4])[0], 300)

    def test_recv_single_text_frame(self):
        a, b = socket.socketpair()
        try:
            b.sendall(_server_frame(b"hello"))
            opcode, payload, _ = latency.recv_message(a, b"")
            self.assertEqual(opcode, 0x1)
            self.assertEqual(payload, b"hello")
        finally:
            a.close()
            b.close()

    def test_recv_fragmented_and_large(self):
        a, b = socket.socketpair()
        try:
            big = b"y" * 5000
            b.sendall(_server_frame(big[:2000], opcode=0x1, fin=False))
            b.sendall(_server_frame(big[2000:], opcode=0x0, fin=True))
            opcode, payload, _ = latency.recv_message(a, b"")
            self.assertEqual(opcode, 0x1)
            self.assertEqual(payload, big)
        finally:
            a.close()
            b.close()

    def test_recv_ping_answered_with_pong(self):
        a, b = socket.socketpair()
        try:
            b.sendall(_server_frame(b"ping-data", opcode=0x9))
            b.sendall(_server_frame(b"after-ping"))
            opcode, payload, _ = latency.recv_message(a, b"")
            self.assertEqual(payload, b"after-ping")
            # server side must have received a masked pong frame
            b.settimeout(2.0)
            hdr = b.recv(2)
            self.assertEqual(hdr[0], 0x8A)  # FIN + pong
            ln = hdr[1] & 0x7F
            mask = b.recv(4)
            masked = b.recv(ln)
            pong = bytes(x ^ mask[i % 4] for i, x in enumerate(masked))
            self.assertEqual(pong, b"ping-data")
        finally:
            a.close()
            b.close()

    def test_recv_close_raises(self):
        a, b = socket.socketpair()
        try:
            b.sendall(_server_frame(b"", opcode=0x8))
            with self.assertRaises(RuntimeError):
                latency.recv_message(a, b"")
        finally:
            a.close()
            b.close()


class TestWsHandshake(unittest.TestCase):
    def test_handshake_validates_accept(self):
        client_sock, server_sock = socket.socketpair()
        key = b"0123456789abcdef"

        def server():
            buf = b""
            while b"\r\n\r\n" not in buf:
                buf += server_sock.recv(4096)
            # extract the key the client sent
            sent_key = None
            for line in buf.decode().split("\r\n"):
                if line.lower().startswith("sec-websocket-key:"):
                    sent_key = line.split(":", 1)[1].strip()
            accept = b64encode(hashlib.sha1(
                (sent_key + latency.WS_GUID).encode()).digest()).decode()
            server_sock.sendall(
                ("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n"
                 "Connection: Upgrade\r\n"
                 f"Sec-WebSocket-Accept: {accept}\r\n\r\n").encode())
            server_sock.close()

        t = threading.Thread(target=server, daemon=True)
        t.start()
        try:
            rest = latency.ws_handshake(client_sock, key=key)
            self.assertEqual(rest, b"")
        finally:
            client_sock.close()
        t.join(timeout=5)

    def test_handshake_rejects_bad_status(self):
        client_sock, server_sock = socket.socketpair()

        def server():
            server_sock.recv(4096)
            server_sock.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
            server_sock.close()

        t = threading.Thread(target=server, daemon=True)
        t.start()
        try:
            with self.assertRaises(RuntimeError):
                latency.ws_handshake(client_sock)
        finally:
            client_sock.close()
        t.join(timeout=5)


# ---------------------------------------------------------------------------
# latency: server timestamps + measure_ws with a fake client
# ---------------------------------------------------------------------------

class TestServerTime(unittest.TestCase):
    def test_trades(self):
        obj = {"channel": "trades",
               "data": [{"coin": "BTC", "time": 1796739465099}]}
        self.assertEqual(latency._server_time_ms(obj), 1796739465099.0)

    def test_all_mids(self):
        # A time field, if ever present, is parsed — but the
        # venue's allMids messages carry none, so in practice
        # this channel is unmeasurable (see the diagnostic in
        # BACKTEST.md: 3 allMids messages in 30s, no time field).
        obj = {"channel": "allMids", "data": {"BTC": "1", "time": 12345}}
        self.assertEqual(latency._server_time_ms(obj), 12345.0)
        obj_no_time = {"channel": "allMids", "data": {"mids": {"BTC": "1"}}}
        self.assertIsNone(latency._server_time_ms(obj_no_time))

    def test_no_timestamp(self):
        self.assertIsNone(latency._server_time_ms(
            {"channel": "subscriptionResponse", "data": {}}))
        self.assertIsNone(latency._server_time_ms({"channel": "trades", "data": []}))
        self.assertIsNone(latency._server_time_ms("not a dict"))
        self.assertIsNone(latency._server_time_ms(
            {"channel": "allMids", "data": {"BTC": "1"}}))


class _FakeSock:
    def settimeout(self, timeout):
        pass


class _FakeWsClient:
    """Pretends to be a connected WsClient; returns canned messages."""

    def __init__(self, n_messages=3):
        self.sock = _FakeSock()
        self.subscribed = []
        self._left = n_messages
        self.closed = False

    def subscribe(self, subs):
        self.subscribed = list(subs)

    def recv_message(self):
        if self._left <= 0:
            # Block past the measurement window, then return one more
            # message so the loop exits cleanly instead of erroring.
            time.sleep(0.30)
            self._left = 1
        self._left -= 1
        now_ms = time.time() * 1000.0
        payload = json.dumps({
            "channel": "trades",
            "data": [{"coin": "BTC", "side": "B", "px": "1",
                      "sz": "0.01", "time": int(now_ms)}],
        }).encode()
        return 0x1, payload

    def close(self):
        self.closed = True


class TestMeasureWs(unittest.TestCase):
    def test_fake_client_reports_delays(self):
        fake = _FakeWsClient(n_messages=3)
        out = latency.measure_ws(
            duration_s=0.2, client=fake,
            clock_skew_fn=lambda: {"skew_s": 0.5, "note": "fake skew"})
        self.assertTrue(out["measured"])
        self.assertIsNone(out["error"])
        self.assertIsNotNone(out["subscribe_to_first_message_ms"])
        self.assertIsNotNone(out["subscribe_to_first_trade_ms"])
        self.assertGreaterEqual(out["messages_received"], 1)
        self.assertEqual(out["clock_skew_s"], 0.5)
        # allMids never arrived in the fake feed: None, not a
        # zeroed dict — absence must not read as "instant".
        self.assertIsNone(out["delays_raw_ms"]["allMids"])
        self.assertIsNone(out["delays_corrected_ms"]["allMids"])
        # raw delay ~0ms (fake stamps the trade just before receipt),
        # corrected ~+500ms after adding the skew
        raw_med = out["delays_raw_ms"]["trades"]["median"]
        corr_med = out["delays_corrected_ms"]["trades"]["median"]
        self.assertLess(abs(raw_med), 50.0)
        # no late-delivery tail in the fake feed
        self.assertEqual(out["tail_trades_raw"]["count_over_2s"], 0)
        self.assertEqual(out["tail_trades_corrected"]["count_over_2s"], 0)
        self.assertAlmostEqual(corr_med, raw_med + 500.0, delta=150.0)
        # only read-only subscriptions were sent
        for sub in fake.subscribed:
            self.assertEqual(sub["method"], "subscribe")
            self.assertNotIn("order", json.dumps(sub).lower())
        self.assertFalse(fake.closed)  # injected client is not closed by measure_ws

    def test_ws_ack_timing_states_boundary(self):
        out = latency.websocket_ack_timing()
        self.assertFalse(out["measured"])
        self.assertIn("never does", out["reason"])


# ---------------------------------------------------------------------------
# ab: graduation, combine, load_coin windowing, synthetic backtest
# ---------------------------------------------------------------------------

def _synthetic_ohlcv(n=60, start_t=1773525600000, start_px=100.0):
    """Synthetic 1h candles with a gentle up-drift; no NaN in strings."""
    t = np.arange(n, dtype=np.int64) * 3_600_000 + start_t
    close = start_px + np.cumsum(np.random.default_rng(7).normal(0.05, 0.4, size=n))
    df = pd.DataFrame({
        "t": t,
        "o": close,
        "h": close + 0.5,
        "l": close - 0.5,
        "c": close,
        "v": np.full(n, 10.0),
    })
    return df


class TestGraduation(unittest.TestCase):
    def test_verdict(self):
        self.assertEqual(ab.graduation_verdict(1.0), "GRADUATE")
        self.assertEqual(ab.graduation_verdict(0.0), "NO-GO")
        self.assertEqual(ab.graduation_verdict(-5.0), "NO-GO")


class TestCombineResults(unittest.TestCase):
    def test_combine_synthetic(self):
        # Fake load_coin: 5 bars per coin, same timestamps.
        fake_t = pd.Series([1000, 2000, 3000, 4000, 5000])
        orig = ab.load_coin
        ab.load_coin = lambda coin, start_ms=ab.START_MS, end_ms=ab.END_MS: \
            pd.DataFrame({"t": fake_t})
        try:
            results = {}
            for coin in ab.COINS:
                trades = pd.DataFrame({
                    "net_pnl": [10.0, -4.0],
                    "gross_pnl": [12.0, -2.0],
                    "fees_usd": [2.0, 2.0],
                })
                equity = pd.Series([10000.0, 10010.0, 10006.0, 10006.0, 10006.0])
                results[coin] = BacktestResult(trades, equity, {})
            out = ab.combine_results(results)
        finally:
            ab.load_coin = orig
        self.assertEqual(out["trades"], 6)
        self.assertAlmostEqual(out["net_pnl_usd"], 18.0)
        self.assertAlmostEqual(out["gross_pnl_usd"], 30.0)
        self.assertAlmostEqual(out["total_fees_usd"], 12.0)
        self.assertAlmostEqual(out["win_rate"], 0.5)
        self.assertAlmostEqual(out["profit_factor"], 30.0 / 12.0)
        self.assertAlmostEqual(out["expectancy_usd"], 3.0)

    def test_combine_zero_trades(self):
        fake_t = pd.Series([1000, 2000, 3000])
        orig = ab.load_coin
        ab.load_coin = lambda coin, start_ms=ab.START_MS, end_ms=ab.END_MS: \
            pd.DataFrame({"t": fake_t})
        try:
            results = {}
            for coin in ab.COINS:
                trades = pd.DataFrame({
                    "net_pnl": pd.Series(dtype=float),
                    "gross_pnl": pd.Series(dtype=float),
                    "fees_usd": pd.Series(dtype=float),
                })
                results[coin] = BacktestResult(
                    trades, pd.Series([10000.0, 10000.0, 10000.0]), {})
            out = ab.combine_results(results)
        finally:
            ab.load_coin = orig
        self.assertEqual(out["trades"], 0)
        self.assertEqual(out["net_pnl_usd"], 0.0)
        self.assertEqual(out["profit_factor"], 0.0)


class TestLoadCoin(unittest.TestCase):
    def test_windowing_on_synthetic_csv(self, tmp_path=None):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data" / "candles").mkdir(parents=True)
            df = _synthetic_ohlcv(n=10)
            df.to_csv(root / "data" / "candles" / "BTC_1h.csv", index=False)
            orig = ab.REPO_ROOT
            ab.REPO_ROOT = root
            try:
                got = ab.load_coin("BTC", start_ms=1773525600000,
                                   end_ms=1773525600000 + 5 * 3_600_000)
                self.assertEqual(len(got), 5)
                self.assertTrue((got["t"] >= 1773525600000).all())
                self.assertTrue((got["t"] < 1773525600000 + 5 * 3_600_000).all())
            finally:
                ab.REPO_ROOT = orig


class TestSyntheticBacktest(unittest.TestCase):
    def test_harness_charges_cost_models(self):
        # Long on bar 15, exit on bar 20: same trade, different cost.
        # (Entry must be past the 14-bar ATR warmup or atr_v is NaN
        # and the harness refuses the trade.)
        df = _synthetic_ohlcv(n=30)
        df["long_entry"] = False
        df["short_entry"] = False
        df["long_exit"] = False
        df["short_exit"] = False
        df.loc[15, "long_entry"] = True
        df.loc[20, "long_exit"] = True
        base = RiskConfig(
            fee_rate=0.00045, slippage_rate=0.0001, stop_atr_mult=10.0,
            risk_frac=0.01, max_leverage=1.0, target_atr_mult=None,
            trail_atr_mult=None, max_hold_bars=100,
            allow_longs=True, allow_shorts=False,
        )
        nets = {}
        grosses = {}
        for model in (TAKER, MAKER_NAIVE, MAKER_HAIRCUT):
            risk = with_costs(base, model)
            res = run_backtest(df, risk, coin="BTC", interval="1h",
                               warmup=0, use_funding=False)
            self.assertEqual(len(res.trades), 1)
            nets[model.name] = res.metrics()["net_pnl_usd"]
            grosses[model.name] = float(res.trades["gross_pnl"].iloc[0])
        # cheaper execution must not lose money vs taker on the same trade
        self.assertGreater(nets["maker_naive"], nets["taker"])
        self.assertGreater(nets["maker_haircut"], nets["taker"])
        self.assertGreater(nets["maker_naive"], nets["maker_haircut"])
        # gross identical across models (same entry/exit prices);
        # only the cost model moves the net
        self.assertAlmostEqual(grosses["taker"], grosses["maker_naive"])
        self.assertAlmostEqual(grosses["taker"], grosses["maker_haircut"])
        # cost ordering: taker fees > haircut fees > naive fees
        self.assertGreater(nets["maker_naive"] - nets["taker"],
                           nets["maker_haircut"] - nets["taker"])

    def test_sharpe_maxdd_synthetic(self):
        eq = pd.Series([10000.0, 10100.0, 9900.0, 10200.0, 10100.0])
        sharpe, maxdd = ab._sharpe_maxdd(eq)
        self.assertTrue(math.isfinite(sharpe))
        # trough 9900 vs running max 10100 -> -200/10100
        self.assertAlmostEqual(maxdd, -200.0 / 10100.0 * 100, places=4)


if __name__ == "__main__":
    unittest.main()
