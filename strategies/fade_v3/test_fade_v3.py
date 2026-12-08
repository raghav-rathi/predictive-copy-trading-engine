"""Unit tests for fade_v3. No network: all HTTP is mocked.

Run: python3 -m unittest discover -s strategies/fade_v3 -t .
"""

import unittest
from unittest import mock

import numpy as np
import pandas as pd

from strategies.fade_loser_book import eligibility as flb
from strategies.fade_v2 import eligibility as elig2
from strategies.fade_v3 import book as book_mod
from strategies.fade_v3 import eligibility as elig
from strategies.markout_universe import fetch as mu_fetch


# ------------------------------------------------------------ helpers ---

def raw_fill(coin="BTC", px="50000", sz="0.01", side="A", time=0,
             start="0.0", closed="0.0", fee="0.0", tid=1, direction=None):
    f = {"coin": coin, "px": px, "sz": sz, "side": side, "time": time,
         "startPosition": start, "closedPnl": closed, "fee": fee,
         "tid": tid}
    if direction is not None:
        f["dir"] = direction
    return f


def candle_df(bars):
    """bars: list of (t_ms, o, h, l, c)."""
    df = pd.DataFrame(bars, columns=["t", "o", "h", "l", "c"])
    return df.set_index("t").sort_index()


def wide_bars(t0, n=200):
    """Hourly bars whose range always touches a 50000 entry price."""
    return [(t0 + i * 3600000, 50000.0, 50100.0, 49900.0, 50050.0)
            for i in range(n)]


class ConstPriceIndex:
    """price_at returns a fixed price per coin (for markout tests)."""

    def __init__(self, prices):
        self._prices = prices

    def price_at(self, coin, t_ms):
        return self._prices.get(coin)


# -------------------------------------------------------------- windows ---

class TestWindows(unittest.TestCase):

    def test_window_constants(self):
        # Verified with `date -d` (UTC): 2026-08-20 14:00 =
        # 1787234400, 2026-11-18 14:00 = 1795010400,
        # 2026-12-08 14:00 = 1796738400.
        self.assertEqual(elig.SCREEN_START_MS, 1787234400000)
        self.assertEqual(elig.SCREEN_END_MS, 1795010400000)
        self.assertEqual(elig.SIM_START_MS, 1795010400000)
        self.assertEqual(elig.SIM_END_MS, 1796738400000)

    def test_screen_is_90_days_and_ends_at_sim_start(self):
        self.assertEqual(elig.SCREEN_END_MS - elig.SCREEN_START_MS,
                         90 * 24 * 3600 * 1000)
        self.assertEqual(elig.SCREEN_END_MS, elig.SIM_START_MS)
        self.assertEqual(elig.SIM_END_MS - elig.SIM_START_MS,
                         20 * 24 * 3600 * 1000)

    def test_sim_end_is_the_spec_end_ms(self):
        self.assertEqual(elig.SIM_END_MS, 1796738400000)


# ------------------------------------------------------------ 15m candles ---

class TestFifteenMinuteCandles(unittest.TestCase):

    def _api(self, t0, t1):
        """Fake candleSnapshot: bars every 15m in [t0, t1), capped
        at the most recent 5000 in the requested range."""
        def fake(payload):
            req = payload["req"]
            lo, hi = req["startTime"], req["endTime"]
            bars = [{"t": t, "o": "100.0", "h": "101.0", "l": "99.0",
                     "c": "100.5", "v": "1.0"}
                    for t in range(max(lo, t0), min(hi, t1), 900000)]
            return bars[-5000:]
        return fake

    def test_backwards_paging_collects_full_range(self):
        t0 = 1792235700000  # 2026-10-17 11:15 UTC (live first 15m bar)
        t1 = 1795010400000  # 2026-11-18 14:00 UTC (screen end)
        with mock.patch.object(flb, "post_info",
                               side_effect=self._api(t0, t1)):
            bars = elig.fetch_15m_candles("BTC", t0, t1, sleep_s=0.0)
        expected = len(list(range(t0, t1, 900000)))
        self.assertEqual(len(bars), expected)
        self.assertEqual(bars[0]["t"], t0)
        self.assertEqual(bars[-1]["t"], t1 - 900000)
        ts = [b["t"] for b in bars]
        self.assertEqual(len(set(ts)), len(ts))  # no duplicates

    def test_empty_range_returns_empty(self):
        # Request entirely before the available history.
        with mock.patch.object(flb, "post_info", return_value=[]):
            bars = elig.fetch_15m_candles("BTC", 1787234400000,
                                          1787234400000 + 5000 * 900000,
                                          sleep_s=0.0)
        self.assertEqual(bars, [])

    def test_fifteen_minute_index_quantisation(self):
        candles = {"BTC": [
            {"t": 1000000, "o": "100.0"},
            {"t": 1900000, "o": "101.0"},
            {"t": 2800000, "o": "102.0"},
        ]}
        idx = elig.FifteenMinutePriceIndex(candles)
        # First bar at/after t: exact boundary and in-between.
        self.assertEqual(idx.price_at("BTC", 1000000), 100.0)
        self.assertEqual(idx.price_at("BTC", 1000001), 101.0)
        self.assertEqual(idx.price_at("BTC", 2800000), 102.0)
        self.assertIsNone(idx.price_at("BTC", 2800001))
        self.assertIsNone(idx.price_at("ETH", 1000000))

    def test_5m_candles_are_empty_over_the_screen_window(self):
        # REGRESSION (the reason v3 uses 15m, not 5m): the API
        # serves no 5m bars inside the screen window -- the earliest
        # 5m bar is ~2026-11-21, inside the SIM window. A 5m
        # request over the screen window must return [].
        with mock.patch.object(flb, "post_info", return_value=[]):
            bars = elig2.fetch_5m_candles(
                "BTC", elig.SCREEN_START_MS, elig.SCREEN_END_MS,
                sleep_s=0.0)
        self.assertEqual(bars, [])


# -------------------------------------------------------------- markout ---

class TestMarkout15m(unittest.TestCase):

    def test_wallet_markout_uses_index_horizon(self):
        # Buy at 50000; index says 51000 at t+horizon -> +2%.
        idx = ConstPriceIndex({"BTC": 51000.0})
        fills = [flb.parse_fill(raw_fill(px="50000", sz="1.0",
                                         time=1000000, tid=i))
                 for i in range(10)]
        mk = flb.wallet_markout(fills, idx, horizon_ms=900_000)
        self.assertAlmostEqual(mk["markout"], 0.02)
        self.assertEqual(mk["n_scored"], 10)

    def test_screen_15m_markout_window_filters_old_fills(self):
        # Markout window starts at t=2000000. A buy at 50000 before
        # it (price would be +2%) must NOT count; a buy after it
        # at 50000 with index price 49000 counts as -2%.
        idx = ConstPriceIndex({"BTC": 49000.0})
        old = [flb.parse_fill(raw_fill(px="50000", sz="1.0",
                                       time=1000000, tid=i))
               for i in range(10)]
        new = [flb.parse_fill(raw_fill(px="50000", sz="1.0",
                                       time=3000000, tid=100 + i,
                                       closed="-10.0", fee="1.0"))
               for i in range(60)]
        row = elig.screen_wallet_15m("w", old + new, idx, None,
                                     markout_start_ms=2000000)
        self.assertAlmostEqual(row["markout"], -0.02)
        self.assertEqual(row["markout_n_in_window"], 60)
        # PnL uses ALL fills (incl. the old ones, which are 0 here).
        self.assertAlmostEqual(row["net_pnl"], 60 * (-11.0))
        self.assertTrue(row["gate_b_pnl_negative"])

    def test_dual_gate_needs_both(self):
        idx = ConstPriceIndex({"BTC": 49000.0})  # entries mark out ~-2%
        fills = []
        for i in range(30):
            t = 3000000 + i * 7200000
            fills.append(flb.parse_fill(raw_fill(
                px="50000", sz="1.0", side="A", time=t, tid=2 * i)))
            fills.append(flb.parse_fill(raw_fill(
                px="48000", sz="1.0", side="B", time=t + 3600000,
                tid=2 * i + 1, closed="-10.0", fee="1.0")))
        row = elig.screen_wallet_15m("w", fills, idx, threshold=-0.01,
                                     markout_start_ms=2000000)
        self.assertTrue(row["gate_a_bottom_decile"])
        self.assertTrue(row["gate_b_pnl_negative"])
        self.assertTrue(row["floors_pass"])
        self.assertTrue(row["eligible"])
        row2 = elig.screen_wallet_15m("w", fills, idx, threshold=-0.03,
                                      markout_start_ms=2000000)
        self.assertFalse(row2["gate_a_bottom_decile"])
        self.assertFalse(row2["eligible"])

    def test_screen_universe_decile(self):
        rows = []
        for i, m in enumerate([-0.05, -0.01, 0.0, 0.01, 0.02,
                               0.03, 0.04, 0.05, 0.06, 0.07]):
            rows.append({
                "label": f"w{i}", "markout": m,
                "gate_a_bottom_decile": False,
                "gate_b_pnl_negative": (i == 0),
                "floors_pass": True, "eligible": False,
            })
        rows, thr = elig.screen_universe(rows)
        self.assertTrue(rows[0]["gate_a_bottom_decile"])
        self.assertTrue(rows[0]["eligible"])
        self.assertFalse(any(r["gate_a_bottom_decile"]
                             for r in rows[1:]))


# ------------------------------------------------------- fill signing ---

class TestFillSigning(unittest.TestCase):
    """The batch-57 sign bug: side "A" is the ASK side (the user
    sold), NOT a buy. Fills must be signed from ``dir`` first."""

    def test_side_a_pairs_only_with_sell_dirs(self):
        # The joint distribution from the 383,998-fill replay:
        # side "A" pairs ONLY with sell-side dirs.
        for direction in ("Close Long", "Open Short", "Sell",
                          "Long > Short"):
            f = raw_fill(side="A", direction=direction)
            self.assertEqual(elig.fill_signed(f), -1, direction)
        for direction in ("Open Long", "Close Short", "Buy",
                          "Short > Long"):
            f = raw_fill(side="B", direction=direction)
            self.assertEqual(elig.fill_signed(f), 1, direction)

    def test_side_fallback_uses_corrected_mapping(self):
        # No dir: side A = sell (-1), side B = buy (+1) -- the
        # reverse of fade_loser_book.parse_fill.
        self.assertEqual(elig.fill_signed(raw_fill(side="A")), -1)
        self.assertEqual(elig.fill_signed(raw_fill(side="B")), 1)
        self.assertEqual(
            elig.fill_signed(raw_fill(side="A", direction="Settlement")),
            -1)

    def test_parse_fill_dir_shape_matches(self):
        raw = raw_fill(px="50000", sz="0.1", side="A",
                       direction="Close Long", closed="10.0", fee="0.5")
        p = elig.parse_fill_dir(raw)
        q = flb.parse_fill(raw)
        self.assertEqual(set(p.keys()), set(q.keys()))
        self.assertEqual(p["signed"], -1)   # dir wins over side
        self.assertEqual(q["signed"], 1)    # batch-57 convention
        self.assertEqual(p["px"], q["px"])
        self.assertEqual(p["closedPnl"], q["closedPnl"])

    def test_maker_close_long_closes_fade_lot(self):
        # REGRESSION: a leader "Close Long" arrives with side "A"
        # (the batch-57 parser reads that as a buy and would OPEN a
        # second fade lot). With dir-based signs it must CLOSE the
        # fade short opened by the leader's "Open Long".
        t0 = elig.SIM_START_MS
        ci = book_mod.CandleIndex({"BTC": candle_df(wide_bars(t0))})
        fills = [
            raw_fill(coin="BTC", px="50000", sz="0.1", side="B",
                     time=t0, start="0.0", tid=1,
                     direction="Open Long"),
            raw_fill(coin="BTC", px="50100", sz="0.1", side="A",
                     time=t0 + 3600000, start="0.1", closed="10.0",
                     fee="0.5", tid=2, direction="Close Long"),
        ]
        summary, trades, open_lots = book_mod.simulate_fade(
            "w", fills, ci, t0, t0 + 48 * 3600000)
        self.assertEqual(summary["n_trades"], 1)
        self.assertEqual(summary["open_lots"], 0)
        self.assertEqual(summary["counters"]["position_mismatches"], 0)
        # Sanity: the batch-57 side-based book gets this wrong
        # (0 trades, 2 open lots) -- proving the dir-based copy.
        from strategies.fade_loser_book import book as flb_book
        s57, _, _ = flb_book.simulate_fade(
            "w", fills, flb_book.CandleIndex({"BTC": candle_df(wide_bars(t0))}),
            t0, t0 + 48 * 3600000)
        self.assertEqual(s57["n_trades"], 0)
        self.assertEqual(s57["open_lots"], 2)


# ------------------------------------------------------------------ book ---

class TestBookCaps(unittest.TestCase):

    def test_open_lot_cap_binds_at_fifty(self):
        # One wallet opens 60 longs; the book must stop at 50 open
        # lots, count 10 capped entries, and close all 50 on the
        # full leader close.
        t0 = elig.SIM_START_MS
        ci = book_mod.CandleIndex({"BTC": candle_df(wide_bars(t0))})
        fills = []
        for i in range(60):
            fills.append(raw_fill(
                coin="BTC", px="50000", sz="0.1", side="B",
                time=t0 + i * 3600000, start=str(0.1 * i), tid=i + 1,
                direction="Open Long"))
        fills.append(raw_fill(
            coin="BTC", px="50100", sz="6.0", side="A",
            time=t0 + 60 * 3600000, start="6.0", closed="600.0",
            fee="1.0", tid=61, direction="Close Long"))
        combined, per_wallet, trades, lots, ex_top = book_mod.simulate_book(
            {"w": fills}, ci, t0, t0 + 200 * 3600000)
        self.assertEqual(combined["peak_open_lots"], 50)
        self.assertEqual(combined["open_lots"], 0)
        self.assertEqual(combined["n_trades"], 50)
        self.assertEqual(
            per_wallet[0]["counters"]["entries_capped_open_lots"], 10)
        self.assertEqual(
            per_wallet[0]["counters"]["entries_filled"], 50)
        # The cap never lets the book exceed 50 concurrent lots.
        self.assertLessEqual(combined["peak_open_lots"],
                             book_mod.MAX_OPEN_LOTS)

    def test_wallet_share_cap_throttles_the_dominant_wallet(self):
        # Wallet A opens 8 lots during the warm-up, then B/C/D join
        # and the rotation continues. Once 4 wallets are active, A
        # (8/26 = 31% of entries) must be share-capped on every
        # further attempt, while B/C/D each fill 6 and then cap.
        t0 = elig.SIM_START_MS
        ci = book_mod.CandleIndex({"BTC": candle_df(wide_bars(t0))})
        fills = {"A": [], "B": [], "C": [], "D": []}
        pos = {"A": 0.0, "B": 0.0, "C": 0.0, "D": 0.0}
        tid = [1]

        def _open(wallet, hour):
            fills[wallet].append(raw_fill(
                coin="BTC", px="50000", sz="0.1", side="B",
                time=t0 + hour * 3600000, start=str(pos[wallet]),
                tid=tid[0], direction="Open Long"))
            tid[0] += 1
            pos[wallet] += 0.1

        for h in range(8):  # warm-up: A alone
            _open("A", h)
        for r in range(8):  # rounds: B, C, D, A
            _open("B", 8 + 4 * r)
            _open("C", 8 + 4 * r + 1)
            _open("D", 8 + 4 * r + 2)
            _open("A", 8 + 4 * r + 3)
        combined, per_wallet, trades, lots, ex_top = book_mod.simulate_book(
            fills, ci, t0, t0 + 200 * 3600000)
        by_wallet = {s["wallet"]: s for s in per_wallet}
        self.assertEqual(by_wallet["A"]["counters"]["entries_filled"], 8)
        self.assertEqual(by_wallet["B"]["counters"]["entries_filled"], 6)
        self.assertEqual(by_wallet["C"]["counters"]["entries_filled"], 6)
        self.assertEqual(by_wallet["D"]["counters"]["entries_filled"], 6)
        self.assertEqual(
            by_wallet["A"]["counters"]["entries_capped_wallet_share"], 8)
        self.assertEqual(
            by_wallet["B"]["counters"]["entries_capped_wallet_share"], 2)
        self.assertEqual(combined["open_lots"], 26)
        self.assertEqual(combined["peak_open_lots"], 26)
        # No wallet's filled entries exceed the cap's intent once
        # active: B/C/D stopped at 6 of 26 (23%).
        for w in ("B", "C", "D"):
            self.assertLessEqual(
                by_wallet[w]["counters"]["entries_filled"], 6)

    def test_share_cap_does_not_bind_below_four_wallets(self):
        # Pigeonhole: with 2 active wallets the 25% shares cannot
        # sum to 100%, so the cap must not bind -- the ex-top-wallet
        # gate is the protection there, not the cap.
        t0 = elig.SIM_START_MS
        ci = book_mod.CandleIndex({"BTC": candle_df(wide_bars(t0))})
        fills = {"A": [], "B": []}
        pos = {"A": 0.0, "B": 0.0}
        for h in range(20):
            w = "A" if h % 2 == 0 else "B"
            fills[w].append(raw_fill(
                coin="BTC", px="50000", sz="0.1", side="B",
                time=t0 + h * 3600000, start=str(pos[w]), tid=h + 1,
                direction="Open Long"))
            pos[w] += 0.1
        combined, per_wallet, trades, lots, ex_top = book_mod.simulate_book(
            fills, ci, t0, t0 + 200 * 3600000)
        by_wallet = {s["wallet"]: s for s in per_wallet}
        self.assertEqual(by_wallet["A"]["counters"]["entries_filled"], 10)
        self.assertEqual(by_wallet["B"]["counters"]["entries_filled"], 10)
        self.assertEqual(
            by_wallet["A"]["counters"]["entries_capped_wallet_share"], 0)
        self.assertEqual(
            by_wallet["B"]["counters"]["entries_capped_wallet_share"], 0)

    def test_ex_top_wallet_net(self):
        # Two wallets: A wins, B loses. Ex-top-wallet must remove
        # A's trades exactly.
        t0 = elig.SIM_START_MS
        ci = book_mod.CandleIndex({"BTC": candle_df(wide_bars(t0))})
        # A: leader opens long at 50000, closes at 48000 -> our
        # short wins ~+$20. B: leader opens long at 50000, closes
        # at 50500 -> our short loses ~-$5.
        fills_a = [
            raw_fill(coin="BTC", px="50000", sz="0.1", side="B",
                     time=t0, start="0.0", tid=1,
                     direction="Open Long"),
            raw_fill(coin="BTC", px="48000", sz="0.1", side="A",
                     time=t0 + 3600000, start="0.1", closed="-10.0",
                     fee="0.5", tid=2, direction="Close Long"),
        ]
        fills_b = [
            raw_fill(coin="BTC", px="50000", sz="0.1", side="B",
                     time=t0, start="0.0", tid=1,
                     direction="Open Long"),
            raw_fill(coin="BTC", px="50500", sz="0.1", side="A",
                     time=t0 + 3600000, start="0.1", closed="10.0",
                     fee="0.5", tid=2, direction="Close Long"),
        ]
        combined, per_wallet, trades, lots, ex_top = book_mod.simulate_book(
            {"A": fills_a, "B": fills_b}, ci, t0, t0 + 200 * 3600000)
        self.assertEqual(combined["n_trades"], 2)
        self.assertEqual(ex_top["wallet"], "A")
        by_wallet = {s["wallet"]: s for s in per_wallet}
        self.assertAlmostEqual(ex_top["net"], by_wallet["B"]["net"])
        self.assertEqual(ex_top["n_trades"], 1)
        # Headline net is positive (A wins more than B loses) but
        # ex-top is negative: a single-wallet book.
        self.assertGreater(combined["net"], 0)
        self.assertLess(ex_top["net"], 0)

    def test_simulate_fade_smoke(self):
        t0 = elig.SIM_START_MS
        ci = book_mod.CandleIndex({"BTC": candle_df(wide_bars(t0))})
        fills = [
            raw_fill(coin="BTC", px="50000", sz="0.1", side="B",
                     time=t0, start="0.0", tid=1,
                     direction="Open Long"),
            raw_fill(coin="BTC", px="50100", sz="0.1", side="A",
                     time=t0 + 3600000, start="0.1", closed="10.0",
                     fee="0.5", tid=2, direction="Close Long"),
        ]
        summary, trades, open_lots = book_mod.simulate_fade(
            "w", fills, ci, t0, t0 + 48 * 3600000)
        self.assertEqual(summary["n_trades"], 1)
        self.assertEqual(summary["counters"]["entries_filled"], 1)
        # We faded the leader's long: short $500 at ~49950, covered
        # at ~50150 -> a loss, before fees.
        self.assertLess(trades[0]["net"], 0.0)

    def test_constants_match_spec(self):
        self.assertEqual(book_mod.NOTIONAL_USD, 500.0)
        self.assertAlmostEqual(book_mod.MAKER_FEE_RATE, 0.00015)
        self.assertAlmostEqual(book_mod.SLIPPAGE_CAP, 0.001)
        self.assertEqual(book_mod.MAX_OPEN_LOTS, 50)
        self.assertAlmostEqual(book_mod.MAX_WALLET_SHARE, 0.25)

    def test_partial_close_keeps_tracked_position(self):
        # REGRESSION (batch-57 book bug, fixed in the fade_v2 copy):
        # after a PARTIAL close the tracked leader position must be
        # the remainder, not 0 -- otherwise the next fill of that
        # coin counts a spurious position_mismatch.
        t0 = elig.SIM_START_MS
        ci = book_mod.CandleIndex({"BTC": candle_df(wide_bars(t0))})
        fills = [
            raw_fill(coin="BTC", px="50000", sz="0.2", side="B",
                     time=t0, start="0.0", tid=1,
                     direction="Open Long"),
            raw_fill(coin="BTC", px="50100", sz="0.1", side="A",
                     time=t0 + 3600000, start="0.2", closed="10.0",
                     fee="0.5", tid=2, direction="Close Long"),
            raw_fill(coin="BTC", px="50200", sz="0.1", side="A",
                     time=t0 + 7200000, start="0.1", closed="10.0",
                     fee="0.5", tid=3, direction="Close Long"),
        ]
        summary, trades, open_lots = book_mod.simulate_fade(
            "w", fills, ci, t0, t0 + 48 * 3600000)
        self.assertEqual(summary["counters"]["position_mismatches"], 0)
        self.assertEqual(summary["n_trades"], 2)
        self.assertEqual(summary["open_lots"], 0)


# -------------------------------------------------------------- universe ---

class TestUniverse(unittest.TestCase):

    def _lb_row(self, address, month_vlm, month_pnl="0", name=None):
        return {
            "ethAddress": address,
            "accountValue": "5000",
            "displayName": name,
            "windowPerformances": [
                ["day", {"pnl": "0", "roi": "0", "vlm": "0"}],
                ["week", {"pnl": "0", "roi": "0", "vlm": "0"}],
                ["month", {"pnl": str(month_pnl), "roi": "0",
                           "vlm": str(month_vlm)}],
                ["allTime", {"pnl": "0", "roi": "0", "vlm": "0"}],
            ],
        }

    def test_rank_by_month_volume_not_pnl(self):
        # The volume-ranked top-40: the biggest month volume wins
        # even when its month PnL is the best (least negative).
        rows = [
            self._lb_row("0x" + "a" * 40, 100000, month_pnl=-9000000),
            self._lb_row("0x" + "b" * 40, 9000000, month_pnl=5000000),
            self._lb_row("0x" + "c" * 40, 500000, month_pnl=-100),
        ]
        ranked = mu_fetch.rank_leaderboard_wallets(
            rows, top_n=2, period="month", metric="vlm")
        self.assertEqual([a for _, a in ranked],
                         ["0x" + "b" * 40, "0x" + "c" * 40])

    def test_rank_excludes_vault_addresses(self):
        vaults = mu_fetch.load_vault_wallets()
        self.assertEqual(len(vaults), 15)
        addrs = {a for _, a in vaults}
        rows = [self._lb_row(a, 9000000) for a in list(addrs)[:2]]
        rows.append(self._lb_row("0x" + "d" * 40, 8000000))
        ranked = mu_fetch.rank_leaderboard_wallets(
            rows, top_n=10, period="month", metric="vlm",
            exclude_addresses=addrs)
        self.assertEqual([a for _, a in ranked], ["0x" + "d" * 40])

    def test_vault_universe_is_fifteen_unique(self):
        vaults = mu_fetch.load_vault_wallets()
        self.assertEqual(len(vaults), 15)
        self.assertEqual(len({a for _, a in vaults}), 15)


class TestSpearman(unittest.TestCase):

    def test_perfect_and_reversed(self):
        self.assertAlmostEqual(
            elig.spearman_rho([1, 2, 3, 4], [1, 2, 3, 4]), 1.0)
        self.assertAlmostEqual(
            elig.spearman_rho([1, 2, 3, 4], [4, 3, 2, 1]), -1.0)

    def test_too_few_or_constant_returns_none(self):
        self.assertIsNone(elig.spearman_rho([1, 2], [1, 2]))
        self.assertIsNone(elig.spearman_rho([1, 1, 1], [1, 2, 3]))


if __name__ == "__main__":
    unittest.main()
