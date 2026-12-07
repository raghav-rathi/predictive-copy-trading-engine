"""Unit tests for fade_v2. No network: all HTTP is mocked.

Run: python3 -m unittest discover -s strategies/fade_v2 -t .
"""

import unittest
from unittest import mock

import numpy as np
import pandas as pd

from strategies.fade_loser_book import eligibility as flb
from strategies.fade_v2 import book as book_mod
from strategies.fade_v2 import eligibility as elig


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


class ConstPriceIndex:
    """price_at returns a fixed price per coin (for markout tests)."""

    def __init__(self, prices):
        self._prices = prices

    def price_at(self, coin, t_ms):
        return self._prices.get(coin)


def lb_row(address, month_pnl, month_vlm, account_value, name=None):
    return {
        "ethAddress": address,
        "accountValue": str(account_value),
        "displayName": name,
        "windowPerformances": [
            ["day", {"pnl": "0", "roi": "0", "vlm": "0"}],
            ["week", {"pnl": "0", "roi": "0", "vlm": "0"}],
            ["month", {"pnl": str(month_pnl), "roi": "0",
                       "vlm": str(month_vlm)}],
            ["allTime", {"pnl": "0", "roi": "0", "vlm": "0"}],
        ],
    }


# --------------------------------------------------------- leaderboard ---

class TestLeaderboardSelection(unittest.TestCase):

    def test_worst_month_pnl_first(self):
        rows = [
            lb_row("0xaaa", -100, 100000, 5000),
            lb_row("0xbbb", -5000, 100000, 5000),
            lb_row("0xccc", -50, 100000, 5000),
        ]
        picked = elig.select_leaderboard_wallets(rows, n=3)
        self.assertEqual([p["address"] for p in picked],
                         ["0xbbb", "0xaaa", "0xccc"])

    def test_volume_band_filters(self):
        rows = [
            lb_row("0xlow", -9000, 49999, 5000),     # below floor
            lb_row("0xhigh", -8000, 20000001, 5000),  # above ceiling
            lb_row("0xok", -7000, 100000, 5000),
            lb_row("0xpoor", -6000, 100000, 99),      # account value
        ]
        picked = elig.select_leaderboard_wallets(rows, n=10)
        self.assertEqual([p["address"] for p in picked], ["0xok"])

    def test_excludes_vault_addresses_case_insensitive(self):
        rows = [lb_row("0xABCDEF", -9000, 100000, 5000)]
        picked = elig.select_leaderboard_wallets(
            rows, exclude_addresses=["0xabcdef"], n=10)
        self.assertEqual(picked, [])

    def test_display_name_used_as_label(self):
        rows = [lb_row("0xabc", -100, 100000, 5000, name="SomeVault")]
        picked = elig.select_leaderboard_wallets(rows, n=1)
        self.assertEqual(picked[0]["label"], "SomeVault")
        self.assertEqual(picked[0]["month_pnl"], -100.0)

    def test_missing_month_window_is_zero_pnl(self):
        row = {"ethAddress": "0xabc", "accountValue": "5000",
               "displayName": None, "windowPerformances": []}
        picked = elig.select_leaderboard_wallets([row], n=1)
        self.assertEqual(len(picked), 0)  # vlm 0 < floor, not selected

    def test_fetch_leaderboard_validates_shape(self):
        with mock.patch.object(elig, "get_json",
                               return_value={"nope": []}):
            with self.assertRaises(ValueError):
                elig.fetch_leaderboard()
        with mock.patch.object(elig, "get_json",
                               return_value={"leaderboardRows": []}):
            self.assertEqual(elig.fetch_leaderboard(), [])

    def test_vault_universe_is_fifteen(self):
        self.assertEqual(len(elig.VAULT_WALLETS), 15)
        addrs = [a for _, a in elig.VAULT_WALLETS]
        self.assertEqual(len(set(addrs)), 15)


# ------------------------------------------------------------ 5m candles ---

class TestFiveMinuteCandles(unittest.TestCase):

    def _api(self, t0, t1):
        """Fake candleSnapshot: bars every 5m in [t0, t1), capped at
        the most recent 5000 in the requested range."""
        def fake(payload):
            req = payload["req"]
            lo, hi = req["startTime"], req["endTime"]
            bars = [{"t": t, "o": "100.0", "h": "101.0", "l": "99.0",
                     "c": "100.5", "v": "1.0"}
                    for t in range(max(lo, t0), min(hi, t1), 300000)]
            return bars[-5000:]
        return fake

    def test_backwards_paging_collects_full_range(self):
        t0 = 1793000000000
        t1 = 1796652000000  # ~42 days of 5m bars (> 5000)
        with mock.patch.object(flb, "post_info",
                               side_effect=self._api(t0, t1)):
            bars = elig.fetch_5m_candles("BTC", t0, t1, sleep_s=0.0)
        expected = len(list(range(t0, t1, 300000)))
        self.assertEqual(len(bars), expected)
        self.assertEqual(bars[0]["t"], t0)
        self.assertEqual(bars[-1]["t"], t1 - 300000)
        ts = [b["t"] for b in bars]
        self.assertEqual(len(set(ts)), len(ts))  # no duplicates

    def test_empty_range_returns_empty(self):
        # Request entirely before the available history.
        with mock.patch.object(flb, "post_info", return_value=[]):
            bars = elig.fetch_5m_candles("BTC", 1788876000000,
                                         1788876000000 + 5000 * 300000,
                                         sleep_s=0.0)
        self.assertEqual(bars, [])

    def test_five_minute_index_quantisation(self):
        candles = {"BTC": [
            {"t": 1000000, "o": "100.0"},
            {"t": 1300000, "o": "101.0"},
            {"t": 1600000, "o": "102.0"},
        ]}
        idx = elig.FiveMinutePriceIndex(candles)
        # First bar at/after t: exact boundary and in-between.
        self.assertEqual(idx.price_at("BTC", 1000000), 100.0)
        self.assertEqual(idx.price_at("BTC", 1000001), 101.0)
        self.assertEqual(idx.price_at("BTC", 1600000), 102.0)
        self.assertIsNone(idx.price_at("BTC", 1600001))
        self.assertIsNone(idx.price_at("ETH", 1000000))


# -------------------------------------------------------------- markout ---

class TestMarkout5m(unittest.TestCase):

    def test_wallet_markout_uses_index_horizon(self):
        # Buy at 50000; index says 51000 at t+horizon -> +2%.
        idx = ConstPriceIndex({"BTC": 51000.0})
        fills = [flb.parse_fill(raw_fill(px="50000", sz="1.0",
                                         time=1000000, tid=i))
                 for i in range(10)]
        mk = flb.wallet_markout(fills, idx, horizon_ms=600_000)
        self.assertAlmostEqual(mk["markout"], 0.02)
        self.assertEqual(mk["n_scored"], 10)

    def test_screen_5m_markout_window_filters_old_fills(self):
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
        row = elig.screen_wallet_5m("w", old + new, idx, None,
                                    markout_start_ms=2000000)
        self.assertAlmostEqual(row["markout"], -0.02)
        self.assertEqual(row["markout_n_in_window"], 60)
        # PnL uses ALL fills (incl. the old ones, which are 0 here).
        self.assertAlmostEqual(row["net_pnl"], 60 * (-11.0))
        self.assertTrue(row["gate_b_pnl_negative"])

    def test_dual_gate_needs_both(self):
        idx = ConstPriceIndex({"BTC": 49000.0})  # entries mark out ~-2%
        # 30 buy/sell pairs: buy 50000, sell 48000 one hour later
        # (hold exactly 1h, the floor). Sells book -$10 PnL.
        fills = []
        for i in range(30):
            t = 3000000 + i * 7200000
            fills.append(flb.parse_fill(raw_fill(
                px="50000", sz="1.0", side="A", time=t, tid=2 * i)))
            fills.append(flb.parse_fill(raw_fill(
                px="48000", sz="1.0", side="B", time=t + 3600000,
                tid=2 * i + 1, closed="-10.0", fee="1.0")))
        # Gate A passes only once a threshold is supplied.
        row = elig.screen_wallet_5m("w", fills, idx, threshold=-0.01,
                                    markout_start_ms=2000000)
        self.assertTrue(row["gate_a_bottom_decile"])
        self.assertTrue(row["gate_b_pnl_negative"])
        self.assertTrue(row["floors_pass"])
        self.assertTrue(row["eligible"])
        row2 = elig.screen_wallet_5m("w", fills, idx, threshold=-0.03,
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
        # 10th percentile of the 10 markouts sits between -0.05
        # and -0.01; only w0 is at/below it.
        self.assertTrue(rows[0]["gate_a_bottom_decile"])
        self.assertTrue(rows[0]["eligible"])
        self.assertFalse(any(r["gate_a_bottom_decile"]
                             for r in rows[1:]))


class TestSpearman(unittest.TestCase):

    def test_perfect_and_reversed(self):
        self.assertAlmostEqual(
            elig.spearman_rho([1, 2, 3, 4], [1, 2, 3, 4]), 1.0)
        self.assertAlmostEqual(
            elig.spearman_rho([1, 2, 3, 4], [4, 3, 2, 1]), -1.0)

    def test_ties_and_partial(self):
        rho = elig.spearman_rho([1, 2, 2, 3], [1, 2, 3, 4])
        self.assertIsNotNone(rho)
        self.assertGreater(rho, 0.9)

    def test_too_few_or_constant_returns_none(self):
        self.assertIsNone(elig.spearman_rho([1, 2], [1, 2]))
        self.assertIsNone(elig.spearman_rho([1, 1, 1], [1, 2, 3]))


# ------------------------------------------------------- fill signing ---

class TestFillSigning(unittest.TestCase):

    def test_dir_mapping(self):
        cases = {
            "Open Long": 1, "Close Short": 1, "Buy": 1,
            "Short > Long": 1,
            "Open Short": -1, "Close Long": -1, "Sell": -1,
            "Long > Short": -1,
        }
        for direction, expected in cases.items():
            f = raw_fill(side="A", direction=direction)
            self.assertEqual(elig.fill_signed(f), expected,
                             direction)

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

    def test_dir_signs_reproduce_start_position(self):
        # A maker-style chain: every fill is side A (sell-side of
        # the book) but dirs show the real position changes. The
        # running position from dir-signs must match startPosition
        # at every fill; side-signs must not.
        chain = [
            ("Open Long", "B", "0.0", "0.10"),
            ("Open Long", "B", "0.10", "0.05"),
            ("Close Long", "A", "0.15", "0.15"),
            ("Open Short", "A", "0.0", "0.20"),
            ("Close Short", "B", "-0.20", "0.20"),
        ]
        fills = [raw_fill(side=s, direction=d, start=sp, sz=sz,
                          time=i * 1000, tid=i)
                 for i, (d, s, sp, sz) in enumerate(chain)]
        pos_dir = 0.0
        pos_side = 0.0
        mid_dir = mid_side = None
        for i, f in enumerate(fills):
            sp = float(f["startPosition"])
            if i > 0:
                self.assertAlmostEqual(pos_dir, sp,
                                       msg=f"dir replay fill {i}")
            pos_dir += elig.parse_fill_dir(f)["signed"] * float(f["sz"])
            pos_side += flb.parse_fill(f)["signed"] * float(f["sz"])
            if i == 1:
                # After the two opening buys: dir says +0.15 long,
                # side-signs say -0.15 (inverted).
                mid_dir, mid_side = pos_dir, pos_side
        self.assertAlmostEqual(mid_dir, 0.15)
        self.assertAlmostEqual(mid_side, -0.15)


# --------------------------------------------------------- budgeted fetch ---

class TestBudgetedFetch(unittest.TestCase):

    def _fills(self, n, t0=1788876000000):
        return [{"coin": "BTC", "px": "50000", "sz": "0.01", "side": "A",
                 "time": t0 + i * 1000, "startPosition": "0",
                 "closedPnl": "0", "fee": "0", "tid": i}
                for i in range(n)]

    def test_subdivides_on_2000_cap(self):
        calls = []

        def fake(payload):
            calls.append((payload["startTime"], payload["endTime"]))
            span = payload["endTime"] - payload["startTime"]
            # Only top-level 30-day chunks return exactly 2000 (and
            # so subdivide); halves return 10.
            if span == 30 * 24 * 3600 * 1000:
                return self._fills(2000)
            return self._fills(10)

        with mock.patch.object(flb, "post_info", side_effect=fake):
            fills, meta = elig.fetch_fills_paged_budgeted(
                "0xabc", chunk_days=30, sleep_s=0.0, max_calls=120)
        self.assertGreater(meta["subdivisions"], 0)
        self.assertFalse(meta["budget_exceeded"])
        # All 3 top chunks subdivided; tids deduped across halves.
        self.assertLessEqual(len(fills), 3 * 2 * 10)

    def test_budget_cap_marks_unusable(self):
        def fake(payload):
            return self._fills(2000)  # always at cap -> always subdivides

        with mock.patch.object(flb, "post_info", side_effect=fake):
            fills, meta = elig.fetch_fills_paged_budgeted(
                "0xabc", chunk_days=30, sleep_s=0.0, max_calls=3)
        self.assertTrue(meta["budget_exceeded"])
        self.assertEqual(meta["calls"], 3)


# ------------------------------------------------------------------ book ---

class TestBookReexport(unittest.TestCase):

    def test_simulate_fade_smoke(self):
        bars = [(1794924000000 + i * 3600000, 50000.0, 50100.0,
                 49900.0, 50050.0) for i in range(48)]
        candles = {"BTC": candle_df(bars)}
        ci = book_mod.CandleIndex(candles)
        t0 = 1794924000000
        # dir-based fills (realistic maker-style sides included):
        # leader opens long, then closes it.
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

    def test_maker_close_long_closes_fade_lot(self):
        # REGRESSION: a leader "Close Long" arrives with side "A"
        # (the batch-57 parser reads that as a buy and would OPEN a
        # second fade lot). With dir-based signs it must CLOSE the
        # fade short opened by the leader's "Open Long".
        bars = [(1794924000000 + i * 3600000, 50000.0, 50100.0,
                 49900.0, 50050.0) for i in range(48)]
        ci = book_mod.CandleIndex({"BTC": candle_df(bars)})
        t0 = 1794924000000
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
        # (0 trades, 2 open lots) -- proving the copy was needed.
        from strategies.fade_loser_book import book as flb_book
        s57, _, _ = flb_book.simulate_fade(
            "w", fills, flb_book.CandleIndex({"BTC": candle_df(bars)}),
            t0, t0 + 48 * 3600000)
        self.assertEqual(s57["n_trades"], 0)
        self.assertEqual(s57["open_lots"], 2)

    def test_constants_match_batch57(self):
        self.assertEqual(book_mod.NOTIONAL_USD, 500.0)
        self.assertAlmostEqual(book_mod.MAKER_FEE_RATE, 0.00015)
        self.assertAlmostEqual(book_mod.SLIPPAGE_CAP, 0.001)

    def test_partial_close_keeps_tracked_position(self):
        # REGRESSION (batch-57 book bug, fixed in this copy): after
        # a PARTIAL close the tracked leader position must be the
        # remainder, not 0 -- otherwise the next fill of that coin
        # counts a spurious position_mismatch.
        bars = [(1794924000000 + i * 3600000, 50000.0, 50100.0,
                 49900.0, 50050.0) for i in range(48)]
        ci = book_mod.CandleIndex({"BTC": candle_df(bars)})
        t0 = 1794924000000
        fills = [
            # Open long 0.2 BTC.
            raw_fill(coin="BTC", px="50000", sz="0.2", side="B",
                     time=t0, start="0.0", tid=1,
                     direction="Open Long"),
            # Partial close: sell 0.1 of the 0.2 long.
            raw_fill(coin="BTC", px="50100", sz="0.1", side="A",
                     time=t0 + 3600000, start="0.2", closed="10.0",
                     fee="0.5", tid=2, direction="Close Long"),
            # Close the remaining 0.1 long.
            raw_fill(coin="BTC", px="50200", sz="0.1", side="A",
                     time=t0 + 7200000, start="0.1", closed="10.0",
                     fee="0.5", tid=3, direction="Close Long"),
        ]
        summary, trades, open_lots = book_mod.simulate_fade(
            "w", fills, ci, t0, t0 + 48 * 3600000)
        self.assertEqual(summary["counters"]["position_mismatches"], 0)
        self.assertEqual(summary["n_trades"], 2)
        self.assertEqual(summary["open_lots"], 0)


if __name__ == "__main__":
    unittest.main()
