"""Unit tests for slow_copy_book. No network access: all HTTP is
mocked and all fills/candles are synthetic.
"""

import json
import sys
import os
import unittest
from unittest import mock

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.slow_copy_book import eligibility as E  # noqa: E402
from strategies.slow_copy_book import book as B  # noqa: E402
from strategies.slow_copy_book import gap_ledger as G  # noqa: E402
import strategies.slow_copy_book.run_backtest as RB  # noqa: E402

T0 = 1794837600000  # 2026-11-16 14:00 UTC


def fill(coin="BTC", ts_ms=T0, px=50000.0, sz=0.1, direction="Open Long",
         closed_pnl="0", fee="0"):
    return {"coin": coin, "time": ts_ms, "px": px, "sz": sz,
            "dir": direction, "closedPnl": closed_pnl, "fee": fee,
            "side": "B" if "Long" in direction and direction.startswith("Open")
                    or "Short" in direction and direction.startswith("Close")
                    else "A"}


def candles_1m(coin="BTC", start_ms=T0, minutes=30, px0=50000.0,
               step=1.0):
    """1m candles: close drifts up by ``step`` per minute."""
    return [(start_ms + i * 60_000, px0 + i * step) for i in range(minutes)]


def df_1h(rows):
    return pd.DataFrame(rows, columns=["t", "o", "h", "l", "c"])


class TestFillHelpers(unittest.TestCase):
    def test_side_sign_dir(self):
        self.assertEqual(E.side_sign(fill(direction="Open Long")), 1)
        self.assertEqual(E.side_sign(fill(direction="Close Short")), 1)
        self.assertEqual(E.side_sign(fill(direction="Open Short")), -1)
        self.assertEqual(E.side_sign(fill(direction="Close Long")), -1)

    def test_side_sign_fallback_side(self):
        self.assertEqual(E.side_sign({"side": "B"}), 1)
        self.assertEqual(E.side_sign({"side": "A"}), -1)
        self.assertEqual(E.side_sign({}), 0)

    def test_fill_time_ms(self):
        self.assertEqual(E.fill_time_ms({"time": T0}), T0)
        self.assertEqual(E.fill_time_ms({}), 0)


class TestFifoPair(unittest.TestCase):
    def test_long_round_trip(self):
        fills = [
            fill(ts_ms=T0, px=50000.0, sz=0.2, direction="Open Long"),
            fill(ts_ms=T0 + 5 * 3600_000, px=51000.0, sz=0.2,
                 direction="Close Long", closed_pnl="200", fee="1"),
        ]
        rts, closes = E.fifo_pair(fills)
        self.assertEqual(len(rts), 1)
        self.assertEqual(rts[0]["side"], 1)
        self.assertEqual(rts[0]["entry_px"], 50000.0)
        self.assertEqual(rts[0]["exit_px"], 51000.0)
        self.assertEqual(rts[0]["hold_s"], 5 * 3600)
        self.assertEqual(len(closes), 1)
        self.assertEqual(closes[0]["hold_s"], 5 * 3600)
        self.assertAlmostEqual(closes[0]["pnl_usd"], 199.0)

    def test_partial_close_splits_lots(self):
        fills = [
            fill(ts_ms=T0, px=50000.0, sz=0.1, direction="Open Long"),
            fill(ts_ms=T0 + 3_600_000, px=50100.0, sz=0.1,
                 direction="Open Long"),
            fill(ts_ms=T0 + 7_200_000, px=50500.0, sz=0.2,
                 direction="Close Long", closed_pnl="90", fee="0"),
        ]
        rts, closes = E.fifo_pair(fills)
        self.assertEqual(len(rts), 2)
        self.assertEqual(rts[0]["entry_px"], 50000.0)
        self.assertEqual(rts[1]["entry_px"], 50100.0)
        self.assertEqual(len(closes), 1)
        self.assertAlmostEqual(closes[0]["hold_s"], 5_400)  # avg 1h/2h

    def test_unmatched_close_skipped(self):
        fills = [fill(ts_ms=T0, px=50000.0, sz=0.1,
                      direction="Close Long", closed_pnl="10")]
        rts, closes = E.fifo_pair(fills)
        self.assertEqual(rts, [])
        self.assertEqual(closes, [])

    def test_short_round_trip(self):
        fills = [
            fill(ts_ms=T0, px=50000.0, sz=0.1, direction="Open Short"),
            fill(ts_ms=T0 + 4 * 3600_000, px=49000.0, sz=0.1,
                 direction="Close Short", closed_pnl="100", fee="0"),
        ]
        rts, closes = E.fifo_pair(fills)
        self.assertEqual(rts[0]["side"], -1)
        self.assertEqual(closes[0]["pnl_usd"], 100.0)

    def test_fifo_pnl_fallback(self):
        # No closedPnl on the close: reconstruct from lots.
        fills = [
            fill(ts_ms=T0, px=50000.0, sz=0.1, direction="Open Long"),
            fill(ts_ms=T0 + 3600_000, px=50200.0, sz=0.1,
                 direction="Close Long", closed_pnl=None, fee="0"),
        ]
        fills[1].pop("closedPnl")
        _, closes = E.fifo_pair(fills)
        self.assertAlmostEqual(closes[0]["pnl_usd"], 20.0)


class TestMarkouts(unittest.TestCase):
    def test_positive_markout_long(self):
        # Price drifts +1/min: 60s later +1, 600s later +10 on 50000.
        lookup = E.CandleLookup({"BTC": candles_1m()})
        f = fill(ts_ms=T0, px=50000.0, direction="Open Long")
        m60 = E.signed_markout_bp(f, lookup, 60)
        m600 = E.signed_markout_bp(f, lookup, 600)
        self.assertAlmostEqual(m60, 1 / 50000 * 10_000, places=4)
        self.assertAlmostEqual(m600, 10 / 50000 * 10_000, places=4)

    def test_negative_markout_short_open(self):
        # Short open while price rises -> negative markout.
        lookup = E.CandleLookup({"BTC": candles_1m()})
        f = fill(ts_ms=T0, px=50000.0, direction="Open Short")
        self.assertLess(E.signed_markout_bp(f, lookup, 60), 0)

    def test_markout_none_without_candle(self):
        lookup = E.CandleLookup({"BTC": candles_1m(minutes=2)})
        f = fill(ts_ms=T0, px=50000.0, direction="Open Long")
        self.assertIsNone(E.signed_markout_bp(f, lookup, 600))

    def test_notional_weighting(self):
        lookup = E.CandleLookup({"BTC": candles_1m()})
        small = fill(ts_ms=T0, px=50000.0, sz=0.01, direction="Open Long")
        big = fill(ts_ms=T0 + 60_000, px=50001.0, sz=1.0,
                   direction="Open Long")
        out = E.notional_weighted_markouts([small, big], lookup)
        # Both fills have +1/px markout at 60s; weighted mean ~0.2bp.
        self.assertAlmostEqual(out["markout_60s_bp"], 0.2, places=2)
        self.assertAlmostEqual(out["markout_60s_coverage"], 1.0)

    def test_candle_lookup_boundaries(self):
        lookup = E.CandleLookup({"BTC": [(T0, 100.0), (T0 + 60_000, 101.0)]})
        self.assertEqual(lookup.price_at_ms("BTC", T0 + 59_999), 100.0)
        self.assertEqual(lookup.price_at_ms("BTC", T0 + 60_000), 101.0)
        self.assertIsNone(lookup.price_at_ms("BTC", T0 + 120_000))
        self.assertIsNone(lookup.price_at_ms("ETH", T0))


class TestDrawdown(unittest.TestCase):
    def test_known_curve(self):
        closes = [
            {"ts_ms": T0, "pnl_usd": 100.0},
            {"ts_ms": T0 + 1, "pnl_usd": -30.0},   # peak 100 -> 70: 30%
            {"ts_ms": T0 + 2, "pnl_usd": 50.0},    # peak 120
            {"ts_ms": T0 + 3, "pnl_usd": -60.0},   # 120 -> 60: 50%
        ]
        self.assertAlmostEqual(E.max_drawdown_pct(closes), 50.0)

    def test_never_positive_is_none(self):
        closes = [{"ts_ms": T0, "pnl_usd": -10.0},
                  {"ts_ms": T0 + 1, "pnl_usd": -5.0}]
        self.assertIsNone(E.max_drawdown_pct(closes))
        self.assertIsNone(E.max_drawdown_pct([]))


def eligible_wallet_fills(n=60):
    """60 fills: 30 long round trips per... two coins (BTC + ETH),
    5h holds, flat entry prices so the rising 1m candles give
    positive markouts. Equal notional per coin (2500/fill)."""
    fills = []
    px = {"BTC": (50000.0, 50100.0), "ETH": (3000.0, 3010.0)}
    sz = {"BTC": 0.05, "ETH": 2500.0 / 3000.0}
    for i in range(15):
        t = T0 + i * 16 * 3600_000
        for coin in ("BTC", "ETH"):
            fills.append(fill(coin=coin, ts_ms=t, px=px[coin][0],
                              sz=sz[coin], direction="Open Long"))
            fills.append(fill(coin=coin, ts_ms=t + 5 * 3600_000,
                              px=px[coin][1], sz=sz[coin],
                              direction="Close Long",
                              closed_pnl="10", fee="0.1"))
    return fills


def single_coin_fills():
    """60 fills, BTC only: 30 long round trips, 5h holds."""
    fills = []
    for i in range(30):
        t = T0 + i * 8 * 3600_000
        fills.append(fill(ts_ms=t, px=50000.0, sz=0.1,
                          direction="Open Long"))
        fills.append(fill(ts_ms=t + 5 * 3600_000, px=50100.0,
                          sz=0.1, direction="Close Long",
                          closed_pnl="10", fee="0.1"))
    return fills


def bad_markout_fills():
    """30 losing long round trips, 5h holds: entries priced above
    the falling candle path, exits near it — markouts negative."""
    fills = []
    for i in range(30):
        t = T0 + i * 8 * 3600_000
        fills.append(fill(ts_ms=t, px=50100.0, sz=0.1,
                          direction="Open Long"))
        fills.append(fill(ts_ms=t + 5 * 3600_000, px=50000.0,
                          sz=0.1, direction="Close Long",
                          closed_pnl="-10", fee="0"))
    return fills


class TestScreenWallet(unittest.TestCase):
    def setUp(self):
        # Rising 1m candles so markouts are positive.
        self.lookup = E.CandleLookup({
            "BTC": candles_1m(start_ms=T0, minutes=60 * 24 * 20,
                              px0=50000.0, step=0.01),
            "ETH": candles_1m(start_ms=T0, minutes=60 * 24 * 20,
                              px0=3000.0, step=0.001),
        })

    def test_eligible_wallet(self):
        res = E.screen_wallet("Good", "0xabc", eligible_wallet_fills(),
                              self.lookup, n_fetched=60)
        self.assertTrue(res["eligible"], res["reasons"])
        self.assertEqual(res["n_fills"], 60)
        self.assertEqual(res["n_closes"], 30)
        self.assertAlmostEqual(res["median_hold_h"], 5.0)
        self.assertLess(res["max_dd_pct"], 30.0)
        self.assertGreater(res["markout_60s_bp"], 0)
        self.assertGreater(res["markout_600s_bp"], 0)

    def test_too_few_trades(self):
        res = E.screen_wallet("Thin", "0xabc",
                              eligible_wallet_fills()[:10], self.lookup)
        self.assertFalse(res["eligible"])
        self.assertTrue(any("fills" in r for r in res["reasons"]))

    def test_fast_wallet_fails_hold(self):
        fills = []
        for i in range(30):
            t = T0 + i * 3600_000
            fills.append(fill(ts_ms=t, px=50000.0, sz=0.1,
                              direction="Open Long"))
            fills.append(fill(ts_ms=t + 600_000, px=50050.0, sz=0.1,
                              direction="Close Long", closed_pnl="5",
                              fee="0"))
        res = E.screen_wallet("Fast", "0xabc", fills, self.lookup)
        self.assertFalse(res["eligible"])
        self.assertTrue(any("median hold" in r for r in res["reasons"]))

    def test_negative_markout_fails(self):
        # Falling candles from the entry price: long opens bought
        # above the path get negative markouts.
        falling = E.CandleLookup(
            {"BTC": candles_1m(start_ms=T0, minutes=60 * 24 * 20,
                               px0=50000.0, step=-0.01)})
        res = E.screen_wallet("Bad", "0xabc", bad_markout_fills(),
                              falling)
        self.assertFalse(res["eligible"])
        self.assertTrue(any("markout" in r for r in res["reasons"]),
                        res["reasons"])

    def test_concentrated_coin_fails(self):
        res = E.screen_wallet("Conc", "0xabc", single_coin_fills(),
                              self.lookup)
        # BTC is 100% of volume here, so it must fail concentration.
        self.assertFalse(res["eligible"])
        self.assertTrue(any("volume" in r for r in res["reasons"]))

    def test_mixed_coins_pass_concentration(self):
        fills = []
        px = {"BTC": (50000.0, 50100.0), "ETH": (3000.0, 3010.0)}
        # Sizes chosen so each coin carries equal notional (2500/fill).
        sz = {"BTC": 0.05, "ETH": 2500.0 / 3000.0}
        for i in range(30):
            t = T0 + i * 8 * 3600_000
            for coin in ("BTC", "ETH"):
                fills.append(fill(coin=coin, ts_ms=t, px=px[coin][0],
                                  sz=sz[coin], direction="Open Long"))
                fills.append(fill(coin=coin, ts_ms=t + 5 * 3600_000,
                                  px=px[coin][1], sz=sz[coin],
                                  direction="Close Long", closed_pnl="5",
                                  fee="0"))
        lookup = E.CandleLookup({
            "BTC": candles_1m(start_ms=T0, minutes=60 * 24 * 20,
                              px0=50000.0, step=0.01),
            "ETH": candles_1m(start_ms=T0, minutes=60 * 24 * 20,
                              px0=3000.0, step=0.001),
        })
        res = E.screen_wallet("Mixed", "0xabc", fills, lookup)
        self.assertTrue(res["eligible"], res["reasons"])
        self.assertAlmostEqual(res["top_coin_share"], 0.5, places=2)

    def test_deep_drawdown_fails(self):
        fills = eligible_wallet_fills()
        # Make the last close a huge loss: peak 30*9.9=297, then -400.
        fills[-1]["closedPnl"] = "-400"
        res = E.screen_wallet("DD", "0xabc", fills, self.lookup)
        self.assertFalse(res["eligible"])
        self.assertTrue(any("DD" in r for r in res["reasons"]))


class TestBook(unittest.TestCase):
    def test_next_bar(self):
        df = df_1h([(T0, 50000, 50100, 49900, 50050),
                    (T0 + 3600_000, 50050, 50200, 50000, 50100)])
        bar = B.next_bar(df, T0 + 1_800_000)
        self.assertEqual(bar["t"], T0 + 3600_000)
        self.assertIsNone(B.next_bar(df, T0 + 3600_000))

    def test_attempt_leg_buy_touch(self):
        bar = {"t": T0, "o": 50000.0, "h": 50100.0, "l": 49900.0,
               "c": 50050.0}
        self.assertTrue(B.attempt_leg(50000.0, 1, bar)["filled"])
        self.assertFalse(B.attempt_leg(49800.0, 1, bar)["filled"])

    def test_attempt_leg_sell_touch(self):
        bar = {"t": T0, "o": 50000.0, "h": 50100.0, "l": 49900.0,
               "c": 50050.0}
        self.assertTrue(B.attempt_leg(50000.0, -1, bar)["filled"])
        self.assertFalse(B.attempt_leg(50200.0, -1, bar)["filled"])

    def test_slippage_cap(self):
        # Buy: bar opens >0.1% above leader px -> miss even if low touches.
        bar = {"t": T0, "o": 50100.0, "h": 50200.0, "l": 49900.0,
               "c": 50150.0}
        leg = B.attempt_leg(50000.0, 1, bar)
        self.assertFalse(leg["filled"])
        self.assertEqual(leg["reason"], "slippage-cap")
        # Sell: bar opens >0.1% below leader px -> miss.
        bar2 = {"t": T0, "o": 49900.0, "h": 50100.0, "l": 49800.0,
                "c": 49950.0}
        leg2 = B.attempt_leg(50000.0, -1, bar2)
        self.assertFalse(leg2["filled"])
        self.assertEqual(leg2["reason"], "slippage-cap")

    def test_no_bar(self):
        leg = B.attempt_leg(50000.0, 1, None)
        self.assertFalse(leg["filled"])
        self.assertEqual(leg["reason"], "no-bar")

    def test_simulate_filled_and_missed(self):
        df = df_1h([
            (T0, 50000, 50100, 49900, 50050),          # bar 0
            (T0 + 3600_000, 50050, 50200, 50000, 50100),  # bar 1
            (T0 + 2 * 3600_000, 50100, 50300, 50050, 50200),  # bar 2
            (T0 + 3 * 3600_000, 50200, 50400, 50100, 50300),  # bar 3
        ])
        candles = {"BTC": df}
        # Trade 1: long 50000 -> 50200; entry fill at 14:30 touches
        # bar 1 (low 50000 <= 50000); exit at 16:30 touches bar 3.
        # Trade 2: long entry px 40000 never touched -> entry-missed.
        rts = [
            {"coin": "BTC", "side": 1, "entry_px": 50000.0,
             "entry_ts_ms": T0 + 1_800_000, "exit_px": 50200.0,
             "exit_ts_ms": T0 + 2 * 3600_000 + 1_800_000,
             "hold_s": 7200.0, "matched_sz": 0.1},
            {"coin": "BTC", "side": 1, "entry_px": 40000.0,
             "entry_ts_ms": T0 + 1_800_000, "exit_px": 41000.0,
             "exit_ts_ms": T0 + 2 * 3600_000 + 1_800_000,
             "hold_s": 7200.0, "matched_sz": 0.1},
        ]
        trades = B.simulate(rts, candles, T0 + 4 * 3600_000)
        self.assertEqual(trades[0]["status"], "filled")
        self.assertAlmostEqual(trades[0]["leader_edge_usd"], 4.0)
        self.assertAlmostEqual(trades[0]["follower_net_usd"],
                               4.0 - 2 * 0.00015 * 1000)
        self.assertEqual(trades[1]["status"], "entry-missed")
        self.assertEqual(trades[1]["follower_net_usd"], 0.0)
        self.assertAlmostEqual(trades[1]["gap_usd"],
                               trades[1]["leader_edge_usd"])

    def test_simulate_exit_missed_marks_at_window_end(self):
        df = df_1h([
            (T0, 50000, 50100, 49900, 50050),
            (T0 + 3600_000, 50050, 50100, 50000, 50075),
        ])
        candles = {"BTC": df}
        # Entry fills on bar 1; exit px 60000 never touched on any
        # later bar (only bar 1 exists after entry, high 50100).
        rts = [{"coin": "BTC", "side": 1, "entry_px": 50000.0,
                "entry_ts_ms": T0 + 1_800_000, "exit_px": 60000.0,
                "exit_ts_ms": T0 + 3600_000 + 1_800_000,
                "hold_s": 3600.0, "matched_sz": 0.1}]
        trades = B.simulate(rts, candles, T0 + 2 * 3600_000)
        self.assertEqual(trades[0]["status"], "exit-missed")
        # Marked at window-end close 50075; one leg of fees.
        self.assertAlmostEqual(trades[0]["follower_exit_px"], 50075.0)
        self.assertAlmostEqual(
            trades[0]["follower_net_usd"],
            (50075 - 50000) / 50000 * 1000 - 0.15, places=4)
        self.assertAlmostEqual(trades[0]["fees_usd"], 0.15)


class TestGapLedger(unittest.TestCase):
    def _trade(self, edge, net, status="filled"):
        return {"leader_edge_usd": edge, "follower_net_usd": net,
                "gap_usd": edge - net, "fees_usd": 0.3, "status": status}

    def test_summarize_medians(self):
        trades = [self._trade(10.0, 8.0), self._trade(20.0, 15.0),
                  self._trade(30.0, 30.0, status="entry-missed")]
        # entry-missed trade: net 0 by construction below
        trades[2]["follower_net_usd"] = 0.0
        trades[2]["gap_usd"] = 30.0
        trades[2]["fees_usd"] = 0.0
        s = G.summarize(trades)
        self.assertEqual(s["n"], 3)
        self.assertEqual(s["n_entry_missed"], 1)
        self.assertAlmostEqual(s["median_gap_usd"], 5.0)
        self.assertAlmostEqual(s["median_leader_edge_usd"], 20.0)
        self.assertAlmostEqual(s["median_gap_share"], 0.25)
        self.assertAlmostEqual(s["book_net_usd"], 23.0)

    def test_summarize_empty(self):
        s = G.summarize([])
        self.assertEqual(s["n"], 0)
        self.assertIsNone(s["median_gap_usd"])

    def test_gate_pass(self):
        trades = [self._trade(10.0, 9.0) for _ in range(100)]
        self.assertEqual(G.gate_verdict(G.summarize(trades))["verdict"],
                         "PASS")

    def test_gate_fail_gap(self):
        trades = [self._trade(10.0, 5.0) for _ in range(100)]
        v = G.gate_verdict(G.summarize(trades))
        self.assertEqual(v["verdict"], "FAIL")

    def test_gate_fail_negative_book(self):
        trades = [self._trade(-10.0, -12.0) for _ in range(100)]
        v = G.gate_verdict(G.summarize(trades))
        self.assertEqual(v["verdict"], "FAIL")

    def test_gate_inconclusive(self):
        trades = [self._trade(10.0, 9.0) for _ in range(50)]
        v = G.gate_verdict(G.summarize(trades))
        self.assertEqual(v["verdict"], "INCONCLUSIVE")


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status = status

    def read(self):
        return json.dumps(self._payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestFetch(unittest.TestCase):
    def test_user_fills_retries_on_429(self):
        import urllib.error

        calls = {"n": 0}

        def fake_urlopen(req, timeout=None):
            calls["n"] += 1
            if calls["n"] == 1:
                raise urllib.error.HTTPError(
                    req.full_url, 429, "slow down", {}, None)
            return FakeResponse([{"coin": "BTC"}])

        with mock.patch.object(RB.urllib.request, "urlopen",
                               side_effect=fake_urlopen):
            with mock.patch.object(RB.time, "sleep"):
                out = RB.fetch_user_fills("0xabc", RB.time.time() + 60)
        self.assertEqual(out, [{"coin": "BTC"}])
        self.assertEqual(calls["n"], 2)

    def test_candle_chunking(self):
        seen = []

        def fake_post(payload, deadline):
            seen.append(payload)
            return [{"t": payload["req"]["startTime"], "c": "50000"}]

        with mock.patch.object(RB, "_post", side_effect=fake_post):
            with mock.patch.object(RB.time, "sleep"):
                rows = RB.fetch_1m_candles(
                    "BTC", T0, T0 + 2 * 5000 * 60_000,
                    RB.time.time() + 60)
        # 10,000 minutes of candles -> 2 chunks of 5,000.
        self.assertEqual(len(seen), 2)
        self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main()
