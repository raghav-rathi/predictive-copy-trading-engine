"""Unit tests for slow_copy_v3 (batch 59, ledger experiment #3).

Self-contained synthetic data only: no network, no HOME reads, no
live fills. Safe to run with HOME pointed at an empty directory::

    python3 -m unittest discover -s strategies/slow_copy_v3 -t . -v
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest

import pandas as pd

from strategies.slow_copy_book.eligibility import side_sign
from strategies.slow_copy_v3.book import (
    COINS,
    attempt_leg,
    last_close_at_or_before,
    next_bar,
    simulate,
)
from strategies.slow_copy_v3.eligibility import (
    MAX_DD_PER_GROSS_VOLUME,
    address_prefix,
    dd_ratio_gross_volume,
    dd_threshold_usd,
    gross_volume_usd,
    load_markout_ranking,
    lookup_ranking,
    screen_wallet_v3,
)
from strategies.slow_copy_v3.gap_ledger import (
    gate_verdict,
    split_realized_unrealized,
    summarize,
)

T0 = 1794146400000  # 2026-11-08 14:00 UTC
HOUR_MS = 3_600_000


def make_fill(coin, t_ms, px, sz, direction, pnl=0.0, fee=0.0,
              side="B", tid=None):
    """One synthetic Hyperliquid fill dict."""
    return {
        "coin": coin,
        "time": str(t_ms),
        "px": str(px),
        "sz": str(sz),
        "dir": direction,
        "closedPnl": str(pnl),
        "fee": str(fee),
        "side": side,
        "tid": tid if tid is not None else f"{coin}-{t_ms}-{direction}",
    }


class RisingPriceStub:
    """price_at_ms stub: price rises slowly with time, per coin."""

    def __init__(self, base=100.0, per_hour=0.05):
        self.base = base
        self.per_hour = per_hour

    def price_at_ms(self, coin, t_ms):
        if t_ms < T0:
            return None
        return self.base + (t_ms - T0) / HOUR_MS * self.per_hour


def build_wallet(n_pairs_per_coin=15, notional=1000.0, hold_h=5.0,
                 close_pnl=10.0, coins=("BTC", "ETH"), spacing_h=6.0,
                 open_px_mult=1.0, close_px_mult=1.0):
    """Synthetic fills: n_pairs_per_coin long round trips per coin.

    Opens at the stub price at open time, closes ``hold_h`` later
    at the stub price then; each close carries ``close_pnl`` net
    PnL. Returns (fills, stub) with the stub's prices consistent
    with the fill prices, so fresh markouts are positive.
    ``open_px_mult`` / ``close_px_mult`` deliberately misprice the
    fills against the stub path (used to force negative fresh
    markouts: opens priced above the path and closes below it make
    both legs' markouts negative).
    """
    stub = RisingPriceStub()
    fills = []
    for coin in coins:
        for i in range(n_pairs_per_coin):
            open_t = T0 + int(i * spacing_h * HOUR_MS)
            close_t = open_t + int(hold_h * HOUR_MS)
            open_px = stub.price_at_ms(coin, open_t) * open_px_mult
            close_px = stub.price_at_ms(coin, close_t) * close_px_mult
            sz = notional / open_px
            fills.append(make_fill(coin, open_t, open_px, sz, "Open Long"))
            fills.append(make_fill(coin, close_t, close_px, sz,
                                   "Close Long", pnl=close_pnl))
    fills.sort(key=lambda f: int(f["time"]))
    return fills, stub


def ranking_row(m600=5.0, m3600=3.0, fills=100):
    return {
        "markout_600s_bp": m600,
        "markout_600s_n": fills,
        "markout_3600s_bp": m3600,
        "markout_3600s_n": fills,
        "fills_w2": fills,
        "net_pnl_w2_usd": 100.0,
        "max_dd_w2_usd": 10.0,
        "addr_prefix": None,
    }


class TestGrossVolumeAnchor(unittest.TestCase):
    def test_gross_volume_sums_notional(self):
        fills = [make_fill("BTC", T0, 100.0, 10.0, "Open Long"),
                 make_fill("ETH", T0, 50.0, 20.0, "Open Long")]
        self.assertAlmostEqual(gross_volume_usd(fills), 2000.0)

    def test_gross_volume_invariant_to_order_splitting(self):
        # One $10k fill vs the same order split into 100 $100 fills.
        whole = [make_fill("BTC", T0, 100.0, 100.0, "Open Long")]
        split = [make_fill("BTC", T0 + i * 1000, 100.0, 1.0, "Open Long",
                           tid=f"split-{i}") for i in range(100)]
        self.assertAlmostEqual(gross_volume_usd(whole),
                               gross_volume_usd(split))
        # ...while the median fill notional collapses 100x.
        from strategies.slow_copy_v2.eligibility import (
            median_fill_notional,
        )
        self.assertAlmostEqual(median_fill_notional(whole), 10000.0)
        self.assertAlmostEqual(median_fill_notional(split), 100.0)

    def test_dd_threshold_is_two_percent_of_volume(self):
        fills = [make_fill("BTC", T0, 100.0, 10.0, "Open Long")]
        self.assertAlmostEqual(dd_threshold_usd(fills), 20.0)
        self.assertEqual(MAX_DD_PER_GROSS_VOLUME, 0.02)

    def test_dd_ratio_none_without_volume(self):
        self.assertIsNone(dd_ratio_gross_volume(100.0, []))

    def test_dd_ratio_value(self):
        fills = [make_fill("BTC", T0, 100.0, 10.0, "Open Long")]
        self.assertAlmostEqual(dd_ratio_gross_volume(10.0, fills), 0.01)


class TestRankingLookup(unittest.TestCase):
    def test_load_ranking_from_file(self):
        data = {"scores_w2": {
            "Aaroh": {"markout_600s_bp": 4.6, "markout_600s_n": 47,
                      "markout_3600s_bp": 34.1, "markout_3600s_n": 47,
                      "fills": 47},
            "LB#2 0xf5d81a13": {"markout_600s_bp": 2.7,
                               "markout_600s_n": 21195,
                               "markout_3600s_bp": 4.8,
                               "markout_3600s_n": 20592,
                               "fills": 21195},
        }}
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                        delete=False) as fh:
            json.dump(data, fh)
            path = fh.name
        try:
            ranking = load_markout_ranking(path)
        finally:
            os.unlink(path)
        self.assertAlmostEqual(ranking["Aaroh"]["markout_600s_bp"], 4.6)
        self.assertAlmostEqual(
            ranking["LB#2 0xf5d81a13"]["markout_3600s_bp"], 4.8)
        self.assertEqual(ranking["LB#2 0xf5d81a13"]["addr_prefix"],
                         "0xf5d81a13")

    def test_load_ranking_missing_file_is_empty(self):
        self.assertEqual(load_markout_ranking("/nonexistent/x.json"), {})

    def test_address_prefix_extraction(self):
        self.assertEqual(address_prefix("LB#12 0x85ecf584"), "0x85ecf584")
        self.assertIsNone(address_prefix("Aaroh"))
        self.assertIsNone(address_prefix(""))

    def test_lookup_exact_label_first(self):
        ranking = {"Aaroh": ranking_row()}
        self.assertIsNotNone(lookup_ranking(ranking, "Aaroh", "0x0"))

    def test_lookup_by_prefix_when_rank_shifts(self):
        # Live label re-ranked LB#2 -> LB#99; the batch-58 row is
        # still found via the address prefix.
        ranking = {"LB#2 0xf5d81a13": dict(
            ranking_row(), addr_prefix="0xf5d81a13")}
        row = lookup_ranking(ranking, "LB#99 0xf5d81a13",
                             "0xf5d81a13" + "00" * 16)
        self.assertIsNotNone(row)
        self.assertAlmostEqual(row["markout_600s_bp"], 5.0)

    def test_lookup_missing_is_none(self):
        self.assertIsNone(lookup_ranking({}, "Aaroh", "0x0"))
        ranking = {"Aaroh": ranking_row()}
        self.assertIsNone(lookup_ranking(ranking, "Nope", "0x1234567890"))


class TestScreenWalletV3(unittest.TestCase):
    def _screen(self, fills, stub, ranking, label="Vault"):
        return screen_wallet_v3(label, "0x" + "ab" * 20, fills, stub,
                                stub, ranking, n_fetched=len(fills))

    def test_passing_wallet(self):
        fills, stub = build_wallet()
        ranking = {"Vault": ranking_row()}
        res = self._screen(fills, stub, ranking)
        self.assertTrue(res["eligible"], res["reasons"])
        self.assertEqual(res["n_fills"], 60)
        self.assertEqual(res["n_closes"], 30)
        self.assertAlmostEqual(res["median_hold_h"], 5.0)
        # Close notionals run slightly above $1,000 (close px > open
        # px at the same size), so the volume is ~$60,073, not
        # exactly $60,000.
        self.assertAlmostEqual(res["gross_volume_usd"], 60000.0, delta=200.0)
        self.assertAlmostEqual(res["max_dd_usd"], 0.0)
        self.assertAlmostEqual(res["dd_threshold_usd"], 1200.0, delta=5.0)
        self.assertAlmostEqual(res["dd_ratio_gross_volume"], 0.0)

    def test_dd_gate_fails_when_slide_exceeds_two_percent(self):
        # Every close loses $200: cum PnL slides to -$6,000 on
        # $60k volume (10%) — far over the 2% ($1,200) allowance.
        fills, stub = build_wallet(close_pnl=-200.0)
        res = self._screen(fills, stub, {"Vault": ranking_row()})
        self.assertFalse(res["eligible"])
        self.assertTrue(any("dollar DD" in r for r in res["reasons"]))
        self.assertAlmostEqual(res["max_dd_usd"], 6000.0)
        self.assertAlmostEqual(res["dd_ratio_gross_volume"], 0.10,
                               delta=0.001)

    def test_v3_passes_where_v2_anchor_fails(self):
        # The motivating case: 600 tiny $10 fills (order-splitting).
        # DD $60 is 1% of the $6,000 gross volume (v3 PASS) but 6x
        # the $10 median fill (v2's 5x gate FAILS).
        fills, stub = build_wallet(n_pairs_per_coin=150, notional=10.0,
                                   close_pnl=-0.20, spacing_h=1.0)
        res = self._screen(fills, stub, {"Vault": ranking_row()})
        self.assertEqual(res["n_fills"], 600)
        self.assertAlmostEqual(res["gross_volume_usd"], 6000.0, delta=50.0)
        self.assertAlmostEqual(res["median_fill_notional_usd"], 10.0,
                               delta=0.1)
        self.assertAlmostEqual(res["max_dd_usd"], 60.0)
        self.assertAlmostEqual(res["dd_ratio_gross_volume"], 0.01,
                               delta=0.001)
        self.assertAlmostEqual(res["dd_ratio_median_trades"], 6.0,
                               delta=0.05)
        self.assertTrue(res["eligible"], res["reasons"])

    def test_markout_gate_requires_both_horizons(self):
        fills, stub = build_wallet()
        # 600s positive but 3600s negative: not copyable at a 4h hold.
        res = self._screen(fills, stub,
                           {"Vault": ranking_row(m600=5.0, m3600=-2.0)})
        self.assertFalse(res["eligible"])
        self.assertTrue(any("1h markout" in r for r in res["reasons"]))
        # Both negative also fails.
        res = self._screen(fills, stub,
                           {"Vault": ranking_row(m600=-1.0, m3600=-2.0)})
        self.assertFalse(res["eligible"])

    def test_no_ranking_fails_explicitly(self):
        fills, stub = build_wallet()
        res = self._screen(fills, stub, {})
        self.assertFalse(res["eligible"])
        self.assertTrue(any("no batch-58" in r for r in res["reasons"]))

    def test_hold_gate(self):
        fills, stub = build_wallet(hold_h=1.0)
        res = self._screen(fills, stub, {"Vault": ranking_row()})
        self.assertFalse(res["eligible"])
        self.assertTrue(any("median hold" in r for r in res["reasons"]))

    def test_concentration_gate(self):
        fills, stub = build_wallet(coins=("BTC",))
        res = self._screen(fills, stub, {"Vault": ranking_row()})
        self.assertFalse(res["eligible"])
        self.assertTrue(any("BTC is 100%" in r for r in res["reasons"]))

    def test_trade_count_gate(self):
        fills, stub = build_wallet(n_pairs_per_coin=5)
        res = self._screen(fills, stub, {"Vault": ranking_row()})
        self.assertFalse(res["eligible"])
        self.assertTrue(any("only 20 fills" in r for r in res["reasons"]))

    def test_fresh_markout_recency_check(self):
        # Fills deliberately mispriced against the stub path (opens
        # 5% above it, closes 5% below it) so BOTH legs' fresh
        # 10min markouts are strongly negative — a plain rising or
        # falling path cannot do this, because open-leg and
        # close-leg markouts cancel on a monotone path.
        fills, stub = build_wallet(open_px_mult=1.05, close_px_mult=0.95)
        res = self._screen(fills, stub, {"Vault": ranking_row()})
        self.assertFalse(res["eligible"])
        self.assertTrue(any("fresh 10min markout" in r
                            for r in res["reasons"]))

    def test_no_caches_flags_not_fails(self):
        fills, _ = build_wallet()
        res = screen_wallet_v3("Vault", "0x" + "ab" * 20, fills, None,
                               None, {"Vault": ranking_row()},
                               n_fetched=len(fills))
        self.assertTrue(res["eligible"], res["reasons"])
        self.assertTrue(any("no 5m candle cache" in f for f in res["flags"]))

    def test_empty_fills(self):
        res = self._screen([], RisingPriceStub(), {"Vault": ranking_row()})
        self.assertFalse(res["eligible"])
        self.assertIn("only 0 fills (< 50)", res["reasons"])


class TestDirFirstSigning(unittest.TestCase):
    def test_side_a_with_close_long_is_a_sell(self):
        # Batch-57 lesson: side "A" = ask/taker-sell. `dir` is the
        # primary source: "Close Long" signs -1 regardless of side.
        fill = make_fill("BTC", T0, 100.0, 1.0, "Close Long", side="A")
        self.assertEqual(side_sign(fill), -1)
        fill = make_fill("BTC", T0, 100.0, 1.0, "Open Short", side="B")
        self.assertEqual(side_sign(fill), -1)
        fill = make_fill("BTC", T0, 100.0, 1.0, "Open Long", side="A")
        self.assertEqual(side_sign(fill), 1)


class TestBookMechanics(unittest.TestCase):
    def test_slippage_cap_blocks_worse_open(self):
        bar = {"t": T0, "o": 102.0, "h": 103.0, "l": 99.0, "c": 101.0}
        # Buy at 100, bar opens 2% above -> slippage cap trips first.
        self.assertEqual(attempt_leg(100.0, 1, bar)["reason"],
                         "slippage-cap")
        # Sell at 100, bar opens 2% below -> cap trips.
        bar2 = {"t": T0, "o": 98.0, "h": 101.0, "l": 97.0, "c": 99.0}
        self.assertEqual(attempt_leg(100.0, -1, bar2)["reason"],
                         "slippage-cap")

    def test_touch_rule(self):
        bar = {"t": T0, "o": 100.05, "h": 100.2, "l": 100.01, "c": 100.1}
        # Buy at 100: bar low 100.01 never touches 100 -> no-touch.
        self.assertEqual(attempt_leg(100.0, 1, bar)["reason"], "no-touch")
        # Sell at 100: bar high 100.2 reaches 100 -> filled.
        self.assertTrue(attempt_leg(100.0, -1, bar)["filled"])
        self.assertEqual(attempt_leg(100.0, -1, bar)["fill_px"], 100.0)

    def test_no_bar_is_a_miss(self):
        self.assertEqual(attempt_leg(100.0, 1, None)["reason"], "no-bar")

    def test_simulate_filled_trade_pays_two_maker_fees(self):
        bars = pd.DataFrame([
            {"t": T0, "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.5},
            {"t": T0 + HOUR_MS, "o": 100.5, "h": 102.0, "l": 100.0,
             "c": 101.5},
            # Exit bar: open within the 0.1% cap of the 102 exit px,
            # high reaches 102 -> sell leg fills.
            {"t": T0 + 2 * HOUR_MS, "o": 102.0, "h": 103.0, "l": 101.5,
             "c": 102.5},
            {"t": T0 + 3 * HOUR_MS, "o": 102.5, "h": 104.0, "l": 102.0,
             "c": 103.5},
        ])
        candles = {c: bars for c in COINS}
        rts = [{"coin": "BTC", "side": 1, "entry_px": 100.0,
                "entry_ts_ms": T0 - 1000, "exit_px": 102.0,
                "exit_ts_ms": T0 + 2 * HOUR_MS - 1000,
                "hold_s": 2 * 3600.0, "matched_sz": 1.0}]
        trades = simulate(rts, candles, T0 + 4 * HOUR_MS)
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0]["status"], "filled")
        # Leader edge +$20 on $1,000; follower pays 2 x $0.15 fees.
        self.assertAlmostEqual(trades[0]["leader_edge_usd"], 20.0)
        self.assertAlmostEqual(trades[0]["follower_net_usd"], 19.70)
        self.assertAlmostEqual(trades[0]["fees_usd"], 0.30)

    def test_next_bar_and_last_close(self):
        bars = pd.DataFrame([
            {"t": T0, "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.5},
            {"t": T0 + HOUR_MS, "o": 100.5, "h": 102.0, "l": 100.0,
             "c": 101.5},
        ])
        self.assertEqual(next_bar(bars, T0)["t"], T0 + HOUR_MS)
        self.assertIsNone(next_bar(bars, T0 + HOUR_MS))
        self.assertAlmostEqual(
            last_close_at_or_before(bars, T0 + HOUR_MS + 1), 101.5)


class TestGapLedger(unittest.TestCase):
    def _trade(self, status, leader_edge, follower_net, fees):
        return {"status": status, "leader_edge_usd": leader_edge,
                "follower_net_usd": follower_net, "fees_usd": fees,
                "gap_usd": leader_edge - follower_net}

    def test_realized_unrealized_split(self):
        trades = [
            self._trade("filled", 20.0, 19.70, 0.30),
            self._trade("entry-missed", 15.0, 0.0, 0.0),
            # Exit-missed: entry fee $0.15 realized; MTM +$5 unrealized.
            self._trade("exit-missed", 10.0, 4.85, 0.15),
        ]
        split = split_realized_unrealized(trades)
        self.assertAlmostEqual(split["realized_net_usd"], 19.70 - 0.15)
        self.assertAlmostEqual(split["unrealized_mtm_usd"], 5.00)
        self.assertEqual(split["n_open_lots"], 1)
        # Invariant: realized + unrealized == blended follower net.
        blended = sum(t["follower_net_usd"] for t in trades)
        self.assertAlmostEqual(
            split["realized_net_usd"] + split["unrealized_mtm_usd"],
            blended)

    def test_summarize_renames_blended(self):
        trades = [self._trade("filled", 20.0, 19.70, 0.30)]
        out = summarize(trades)
        self.assertIn("book_net_blended_usd", out)
        self.assertNotIn("book_net_usd", out)
        self.assertAlmostEqual(out["realized_net_usd"], 19.70)
        self.assertEqual(out["n"], 1)

    def test_gate_inconclusive_below_100(self):
        trades = [self._trade("filled", 20.0, 19.70, 0.30)] * 50
        verdict = gate_verdict(summarize(trades))
        self.assertEqual(verdict["verdict"], "INCONCLUSIVE")

    def test_gate_pass(self):
        trades = [self._trade("filled", 20.0, 19.70, 0.30)] * 120
        verdict = gate_verdict(summarize(trades))
        self.assertEqual(verdict["verdict"], "PASS", verdict["reasons"])

    def test_gate_fails_on_negative_realized(self):
        trades = [self._trade("filled", 20.0, -5.0, 0.30)] * 120
        verdict = gate_verdict(summarize(trades))
        self.assertEqual(verdict["verdict"], "FAIL")


if __name__ == "__main__":
    unittest.main()
