"""Unit tests for fade_loser_book. No network: all HTTP is mocked.

Run: python3 -m unittest discover -s strategies/fade_loser_book -t .
"""

import unittest
from unittest import mock

import numpy as np
import pandas as pd

from strategies.fade_loser_book import book as book_mod
from strategies.fade_loser_book import eligibility as elig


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


H = 3600 * 1000


def bar_df():
    # 4 hourly bars: closes 50000, 50200, 52000, 52000.
    return candle_df([
        (0, 49000, 51000, 49000, 50000),
        (H, 50000, 50500, 49500, 50200),
        (2 * H, 50200, 53000, 50000, 52000),
        (3 * H, 52000, 52500, 51000, 52000),
    ])


# --------------------------------------------------------- markout ---

class TestMarkout(unittest.TestCase):
    def test_bar_close_price_index(self):
        idx = elig.BarClosePriceIndex({"BTC": bar_df()})
        self.assertEqual(idx.price_at("BTC", 1800000), 50000)
        self.assertEqual(idx.price_at("BTC", H + 1800000), 50200)
        self.assertIsNone(idx.price_at("BTC", -1))
        self.assertIsNone(idx.price_at("ETH", 1800000))
        self.assertIsNone(idx.price_at("BTC", 4 * H))  # past the cache

    def test_wallet_markout_known_values(self):
        idx = elig.BarClosePriceIndex({"BTC": bar_df()})
        # Buy 1 @100 in bar0 (close 50000) -- not BTC prices; use a
        # dedicated tiny index instead.
        df = candle_df([(0, 100, 100, 100, 100),
                        (H, 100, 110, 100, 110),
                        (2 * H, 110, 110, 110, 105)])
        idx = elig.BarClosePriceIndex({"BTC": df})
        fills = [
            # buy @100, bar1 close 110 -> +10%
            elig.parse_fill(raw_fill(px="100", sz="1", side="A",
                                     time=H + 1000, tid=1)),
            # sell @110, bar1 close 110 -> 0%
            elig.parse_fill(raw_fill(px="110", sz="1", side="B",
                                     time=H + 2000, tid=2)),
            # buy @110, bar2 close 105 -> -4.545%
            elig.parse_fill(raw_fill(px="110", sz="2", side="A",
                                     time=2 * H + 1000, tid=3)),
        ] * 4  # x4 -> 12 scored fills (needs >= MARKOUT_MIN_FILLS=10)
        out = elig.wallet_markout(fills, idx)
        # notional-weighted: (100*0.10 + 110*0 + 220*(-0.0454545)) / 430
        expected = (100 * 0.10 + 220 * (-5 / 110)) / 430
        self.assertAlmostEqual(out["markout"], expected, places=9)
        self.assertEqual(out["n_scored"], 12)
        self.assertEqual(out["n_skipped"], 0)

    def test_wallet_markout_skips_uncovered_coins(self):
        idx = elig.BarClosePriceIndex({"BTC": bar_df()})
        fills = [elig.parse_fill(raw_fill(coin="SOL", px="100", sz="1",
                                          side="A", time=1000, tid=1))]
        out = elig.wallet_markout(fills, idx)
        self.assertIsNone(out["markout"])
        self.assertEqual(out["n_skipped"], 1)

    def test_wallet_markout_needs_min_fills(self):
        idx = elig.BarClosePriceIndex({"BTC": bar_df()})
        fills = [elig.parse_fill(raw_fill(px="50000", sz="0.01", side="A",
                                          time=1000, tid=1))]
        out = elig.wallet_markout(fills, idx)
        self.assertIsNone(out["markout"])  # < MARKOUT_MIN_FILLS scored
        self.assertEqual(out["n_scored"], 1)

    def test_minute_price_index(self):
        candles = {"BTC": [{"t": 60000, "o": "101"},
                           {"t": 120000, "o": "102"}]}
        idx = elig.MinutePriceIndex(candles)
        # price at t+60s: first minute boundary >= 70000 is 120000.
        self.assertEqual(idx.price_at("BTC", 70000), 102)
        self.assertIsNone(idx.price_at("BTC", 99999999))

    def test_bottom_decile_threshold(self):
        vals = [float(i) for i in range(10)]  # 0..9
        # 10th percentile, linear: 0.9
        self.assertAlmostEqual(elig.bottom_decile_threshold(vals), 0.9)
        self.assertIsNone(elig.bottom_decile_threshold([]))


# --------------------------------------------------------- dual gate ---

def _screen_fills(n=60, net=-100.0, markout=-0.05, hold_h=2.0):
    """Synthetic 90-day fills: n fills, net PnL, a fixed markout, and
    a fixed round-trip hold. Markout is forced by building a price
    index whose bar closes sit ``markout`` away from the fill px."""
    fills = []
    # Each round trip: open long 1 @100 at t, close @100*(1+markout) at
    # t+hold. The close fill prices AT the bar close, so its markout
    # is ~0 and the wallet markout is carried by the opens alone
    # (otherwise open/close markouts cancel exactly).
    # closedPnl on the close fill carries the PnL; fee 0 for clarity.
    per_close = net / (n // 2)
    close_px = str(100 * (1 + markout))
    t = elig.WINDOW_START_MS + 1000
    tid = 0
    for _ in range(n // 2):
        tid += 1
        fills.append(elig.parse_fill(raw_fill(
            px="100", sz="1", side="A", time=t, start="0.0",
            closed="0.0", fee="0.0", tid=tid)))
        tid += 1
        fills.append(elig.parse_fill(raw_fill(
            px=close_px, sz="1", side="B", time=t + int(hold_h * H),
            start="1.0", closed=str(per_close), fee="0.0", tid=tid)))
        t += 2 * H
    # Price index: every bar closes at 100*(1+markout) so a buy's
    # markout == markout.
    close = 100 * (1 + markout)
    bars = [(elig.WINDOW_START_MS + i * H, 100, 100, 100, close)
            for i in range(3000)]
    idx = elig.BarClosePriceIndex({"BTC": candle_df(bars)})
    return fills, idx


class TestDualGate(unittest.TestCase):
    def _row(self, **kw):
        fills, idx = _screen_fills(**kw)
        rows = [elig.screen_wallet("w", fills, idx, None)]
        rows, thr = elig.screen_universe(rows)
        return rows[0], thr

    def test_both_gates_pass(self):
        row, _ = self._row()
        self.assertTrue(row["gate_a_bottom_decile"])  # sole wallet: decile
        self.assertTrue(row["gate_b_pnl_negative"])
        self.assertTrue(row["floors_pass"])
        self.assertTrue(row["eligible"])

    def test_gate_a_only_is_not_eligible(self):
        # Markout deeply negative but PnL positive.
        row, _ = self._row(net=+500.0)
        self.assertTrue(row["gate_a_bottom_decile"])
        self.assertFalse(row["gate_b_pnl_negative"])
        self.assertFalse(row["eligible"])

    def test_gate_b_only_is_not_eligible(self):
        # PnL negative, but markout is the BEST in the universe:
        # build a 10-wallet universe where this wallet is top.
        fills, idx = _screen_fills(net=-100.0, markout=+0.05)
        rows = [elig.screen_wallet(f"w{i}", fills, idx, None)
                for i in range(9)]
        good, idx2 = _screen_fills(net=-100.0, markout=-0.05)
        rows.append(elig.screen_wallet("w9", good, idx2, None))
        rows, thr = elig.screen_universe(rows)
        by_label = {r["label"]: r for r in rows}
        self.assertTrue(by_label["w0"]["gate_b_pnl_negative"])
        self.assertFalse(by_label["w0"]["gate_a_bottom_decile"])
        self.assertFalse(by_label["w0"]["eligible"])
        self.assertTrue(by_label["w9"]["eligible"])

    def test_neither_gate(self):
        row, _ = self._row(net=+500.0, markout=+0.05)
        self.assertFalse(row["eligible"])

    def test_trade_count_floor(self):
        row, _ = self._row(n=40)
        self.assertFalse(row["floors_pass"])
        self.assertFalse(row["eligible"])

    def test_median_hold_floor(self):
        row, _ = self._row(hold_h=0.5)  # 30-min holds: uncopyable
        self.assertFalse(row["floors_pass"])
        self.assertFalse(row["eligible"])
        self.assertLess(row["median_hold_ms"], elig.MIN_MEDIAN_HOLD_MS)

    def test_unscored_markout_fails_gate_a(self):
        # Fills only in a coin without candles -> no markout.
        fills = [elig.parse_fill(raw_fill(coin="SOL", px="100", sz="1",
                                          side="A",
                                          time=elig.WINDOW_START_MS + 1000,
                                          tid=i)) for i in range(60)]
        idx = elig.BarClosePriceIndex({"BTC": bar_df()})
        row = elig.screen_wallet("w", fills, idx, None)
        self.assertIsNone(row["markout"])
        self.assertFalse(row["gate_a_bottom_decile"])

    def test_wallet_pnl_sums_closed_minus_fees(self):
        fills = [
            elig.parse_fill(raw_fill(closed="10.0", fee="0.5", tid=1)),
            elig.parse_fill(raw_fill(closed="-4.0", fee="0.5", tid=2)),
        ]
        out = elig.wallet_pnl(fills)
        self.assertAlmostEqual(out["gross_closed_pnl"], 6.0)
        self.assertAlmostEqual(out["fees"], 1.0)
        self.assertAlmostEqual(out["net"], 5.0)

    def test_fifo_round_trips_partial_close(self):
        fills = [
            elig.parse_fill(raw_fill(px="100", sz="2", side="A",
                                     time=1000, tid=1)),
            elig.parse_fill(raw_fill(px="110", sz="1", side="B",
                                     time=1000 + H, tid=2)),
        ]
        lots = elig.fifo_round_trips(fills)
        self.assertEqual(len(lots), 1)
        self.assertEqual(lots[0]["hold_ms"], H)
        self.assertAlmostEqual(lots[0]["sz"], 1.0)
        self.assertEqual(elig.median_hold_ms(fills), H)


# ------------------------------------------------------------ book ---

class TestBook(unittest.TestCase):
    def setUp(self):
        self.ci = book_mod.CandleIndex({"BTC": bar_df()})

    def test_entry_touch_rules(self):
        bar = (H, 50500, 49500, 50200)
        self.assertTrue(book_mod.entry_touched(-1, 50000, bar))   # short
        self.assertFalse(book_mod.entry_touched(-1, 50600, bar))  # high short
        self.assertTrue(book_mod.entry_touched(+1, 50000, bar))   # long
        self.assertFalse(book_mod.entry_touched(+1, 49400, bar))  # low long

    def test_slippage_cap(self):
        self.assertAlmostEqual(book_mod.apply_slippage_cap(-1, 50000),
                               49950.0)
        self.assertAlmostEqual(book_mod.apply_slippage_cap(+1, 50000),
                               50050.0)

    def test_fade_short_loses_when_leader_wins(self):
        # Leader: open long 0.01 @50000 (t=0.5h), close @52000 (t=1.5h).
        fills = [
            raw_fill(px="50000", sz="0.01", side="A", time=H // 2,
                     start="0.0", tid=1),
            raw_fill(px="52000", sz="0.01", side="B", time=H + H // 2,
                     start="0.01", tid=2),
        ]
        summary, trades, open_lots = book_mod.simulate_fade(
            "w", fills, self.ci, 0, 4 * H)
        self.assertEqual(summary["n_trades"], 1)
        self.assertEqual(summary["counters"]["entries_missed"], 0)
        t = trades[0]
        self.assertEqual(t["fade_side"], -1)
        self.assertAlmostEqual(t["entry_px"], 49950.0)
        self.assertAlmostEqual(t["exit_px"], 51948.0)
        self.assertAlmostEqual(t["gross"], -20.0, places=6)
        self.assertAlmostEqual(t["fees"], 0.153, places=6)
        self.assertAlmostEqual(t["net"], -20.153, places=6)
        self.assertAlmostEqual(summary["net"], -20.153, places=6)

    def test_fade_short_wins_when_leader_loses(self):
        fills = [
            raw_fill(px="50000", sz="0.01", side="A", time=H // 2,
                     start="0.0", tid=1),
            raw_fill(px="48000", sz="0.01", side="B", time=H + H // 2,
                     start="0.01", tid=2),
        ]
        summary, trades, _ = book_mod.simulate_fade(
            "w", fills, self.ci, 0, 4 * H)
        self.assertEqual(summary["n_trades"], 1)
        self.assertAlmostEqual(trades[0]["gross"], 20.0, places=6)
        self.assertAlmostEqual(trades[0]["net"], 20.0 - 0.075 - 0.072,
                               places=6)

    def test_fade_long_mirrors_leader_short(self):
        # Leader opens short @52000 (bar2 high 53000 touches for our
        # long? No -- long needs next-bar LOW <= px; bar3 low is 51000,
        # so entry fills). Leader covers @50000.
        fills = [
            raw_fill(px="52000", sz="0.01", side="B", time=2 * H + H // 2,
                     start="0.0", tid=1),
            raw_fill(px="50000", sz="0.01", side="A", time=3 * H + H // 2,
                     start="-0.01", tid=2),
        ]
        summary, trades, _ = book_mod.simulate_fade(
            "w", fills, self.ci, 0, 4 * H)
        self.assertEqual(summary["n_trades"], 1)
        self.assertEqual(trades[0]["fade_side"], +1)
        # long entry 52000*1.001=52052, exit 50000*1.001=50050:
        # gross = size*(50050-52052) < 0 (leader won, fade loses).
        self.assertLess(trades[0]["gross"], 0)

    def test_missed_entry_is_counted_never_chased(self):
        # Leader buys @50000 at t=0.5h; next bar (bar1) high is 50500,
        # so use a px above the bar high to force a miss.
        fills = [
            raw_fill(px="50600", sz="0.01", side="A", time=H // 2,
                     start="0.0", tid=1),
            raw_fill(px="52000", sz="0.01", side="B", time=H + H // 2,
                     start="0.01", tid=2),
        ]
        summary, trades, _ = book_mod.simulate_fade(
            "w", fills, self.ci, 0, 4 * H)
        self.assertEqual(summary["n_trades"], 0)
        self.assertEqual(summary["counters"]["entries_missed"], 1)
        self.assertEqual(summary["counters"]["exits_skipped_no_lot"], 1)

    def test_flip_opens_fade_in_new_direction(self):
        # Leader long 0.01 @50000, then sells 0.02 @51000 (close + flip
        # short). Fade: short lot closed, then a fade LONG opened.
        fills = [
            raw_fill(px="50000", sz="0.01", side="A", time=H // 2,
                     start="0.0", tid=1),
            raw_fill(px="51000", sz="0.02", side="B", time=H + H // 2,
                     start="0.01", tid=2),
        ]
        summary, trades, open_lots = book_mod.simulate_fade(
            "w", fills, self.ci, 0, 4 * H)
        self.assertEqual(summary["n_trades"], 1)  # the closed fade short
        self.assertEqual(summary["counters"]["entries_filled"], 2)
        self.assertEqual(len(open_lots), 1)       # the fade long is open
        self.assertEqual(open_lots[0]["fade_side"], +1)

    def test_open_lot_marked_to_market_at_window_end(self):
        fills = [raw_fill(px="50000", sz="0.01", side="A", time=H // 2,
                          start="0.0", tid=1)]
        summary, trades, open_lots = book_mod.simulate_fade(
            "w", fills, self.ci, 0, 4 * H)
        self.assertEqual(summary["n_trades"], 0)
        self.assertEqual(len(open_lots), 1)
        # short @49950, last close 52000 -> unrealised -20.501...
        size = 500 / 49950
        self.assertAlmostEqual(open_lots[0]["unrealised"],
                               size * (49950 - 52000), places=6)

    def test_non_candle_coin_skipped(self):
        fills = [raw_fill(coin="SOL", px="100", sz="1", side="A",
                          time=1000, tid=1)]
        summary, _, _ = book_mod.simulate_fade("w", fills, self.ci,
                                               0, 4 * H)
        self.assertEqual(summary["counters"]["skipped_no_candles"], 1)
        self.assertEqual(summary["n_trades"], 0)

    def test_half_size_notional(self):
        fills = [
            raw_fill(px="50000", sz="0.01", side="A", time=H // 2,
                     start="0.0", tid=1),
            raw_fill(px="52000", sz="0.01", side="B", time=H + H // 2,
                     start="0.01", tid=2),
        ]
        _, trades, _ = book_mod.simulate_fade("w", fills, self.ci,
                                              0, 4 * H)
        self.assertAlmostEqual(trades[0]["notional"], 500.0)
        self.assertAlmostEqual(trades[0]["sz"], 500 / 49950.0)

    def test_combine_summaries_additive_fields(self):
        s1 = {"n_trades": 2, "wins": 1, "losses": 1, "gross": 10.0,
              "fees": 1.0, "net": 9.0, "open_lots": 0,
              "open_unrealised": 0.0}
        s2 = {"n_trades": 3, "wins": 0, "losses": 3, "gross": -5.0,
              "fees": 1.5, "net": -6.5, "open_lots": 1,
              "open_unrealised": -2.0}
        out = book_mod.combine_summaries([s1, s2])
        self.assertEqual(out["n_trades"], 5)
        self.assertAlmostEqual(out["net"], 2.5)
        self.assertAlmostEqual(out["expectancy"], 0.5)
        self.assertEqual(out["open_lots"], 1)


# ------------------------------------------------------- fetch paging ---

class TestFetchPaging(unittest.TestCase):
    def test_subdivides_on_2000_fill_chunk(self):
        # Fake API: any range longer than 7 days returns exactly 2000
        # fills (the cap); shorter ranges return 10.
        calls = []

        def fake_post(payload, **kw):
            calls.append(payload)
            lo, hi = payload["startTime"], payload["endTime"]
            n = 2000 if hi - lo > 7 * 24 * 3600 * 1000 else 10
            return [{"coin": "BTC", "px": "50000", "sz": "0.01",
                     "side": "A", "time": lo + 1000 * (i + 1),
                     "startPosition": "0.0", "closedPnl": "0.0",
                     "fee": "0.0",
                     "tid": hash((lo, i)) & 0xFFFFFFFF}
                    for i in range(n)]

        with mock.patch.object(elig, "post_info",
                               side_effect=fake_post):
            fills, meta = elig.fetch_fills_paged(
                "0xabc", start_ms=0,
                end_ms=15 * 24 * 3600 * 1000, chunk_days=15, sleep_s=0)
        self.assertGreater(meta["subdivisions"], 0)
        self.assertEqual(meta["truncated_chunks"], [])
        self.assertTrue(all(fills[i]["time"] <= fills[i + 1]["time"]
                            for i in range(len(fills) - 1)))
        self.assertEqual(len({f["tid"] for f in fills}), len(fills))

    def test_parse_fill_side_sign(self):
        buy = elig.parse_fill(raw_fill(side="A"))
        sell = elig.parse_fill(raw_fill(side="B"))
        self.assertEqual(buy["signed"], 1)
        self.assertEqual(sell["signed"], -1)


if __name__ == "__main__":
    unittest.main()
