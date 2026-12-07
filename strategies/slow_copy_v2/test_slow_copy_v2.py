"""Unit tests for slow_copy_v2. No network access: all HTTP is mocked
and all fills/candles are synthetic.

Covers the v2 changes vs batch 57: the dollar-drawdown gate (and
the %-> $ regression it fixes), the batch-57 markout-ranking input,
the fresh-10min recency check, the time-paged fill fetch, and the
realized/unrealized ledger split.
"""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.slow_copy_v2 import eligibility as E  # noqa: E402
from strategies.slow_copy_v2 import book as B  # noqa: E402
from strategies.slow_copy_v2 import gap_ledger as G  # noqa: E402
import strategies.slow_copy_v2.run_backtest as RB  # noqa: E402

T0 = 1794060000000  # 2026-11-07 14:00 UTC
H = 3_600_000


def fill(coin="BTC", ts_ms=T0, px=50000.0, sz=0.1, direction="Open Long",
         closed_pnl="0", fee="0", tid=None):
    f = {"coin": coin, "time": ts_ms, "px": px, "sz": sz,
         "dir": direction, "closedPnl": closed_pnl, "fee": fee,
         "side": "B" if ("Long" in direction
                         and direction.startswith("Open")
                         or "Short" in direction
                         and direction.startswith("Close"))
                 else "A"}
    if tid is not None:
        f["tid"] = tid
    return f


def long_round_trips(coin, n, entry_px=50000.0, exit_px=51000.0,
                     hold_h=5, pnl="100", fee="1", sz=0.1,
                     start_ms=T0):
    """n long round trips on one coin: opens, then closes ~hold_h later.

    Each close carries closedPnl ``pnl`` minus ``fee``. Opens are
    spaced 1h apart starting at ``start_ms``; closes follow after
    the last open + hold_h.
    """
    fills = []
    for i in range(n):
        fills.append(fill(coin=coin, ts_ms=start_ms + i * H,
                          px=entry_px, sz=sz, direction="Open Long"))
    for i in range(n):
        fills.append(fill(coin=coin,
                          ts_ms=start_ms + n * H + hold_h * H + i * H,
                          px=exit_px, sz=sz, direction="Close Long",
                          closed_pnl=pnl, fee=fee))
    return fills


def ranking(m60=2.0, m600=5.0):
    return {"W": {"markout_60s_bp": m60, "markout_60s_n": 100,
                  "markout_600s_bp": m600, "markout_600s_n": 100,
                  "markout_900s_bp": 1.0, "fills_w2": 100}}


def short_hold_round_trips(coin, n, entry_px=50000.0, exit_px=51000.0,
                           hold_h=1, pnl="100", fee="1", sz=0.1,
                           start_ms=T0):
    """n long round trips with a true ~hold_h hold: each close follows
    its own open by hold_h and precedes the next open (FIFO pairs
    each close with its own open)."""
    fills = []
    for i in range(n):
        fills.append(fill(coin=coin, ts_ms=start_ms + i * 2 * H,
                          px=entry_px, sz=sz, direction="Open Long"))
        fills.append(fill(coin=coin,
                          ts_ms=start_ms + i * 2 * H + hold_h * H,
                          px=exit_px, sz=sz, direction="Close Long",
                          closed_pnl=pnl, fee=fee))
    return fills


class FakeCache:
    """CandleCache stand-in: price_at_ms from a fixed (t_ms, close)
    series; returns None when t_ms falls after the last candle's
    interval ends (like the real cache)."""

    def __init__(self, rows, interval_ms=300_000):
        self._rows = sorted(rows)
        self._interval_ms = interval_ms

    def price_at_ms(self, coin, t_ms):
        best = None
        for t, c in self._rows:
            if t <= t_ms:
                best = (t, c)
            else:
                break
        if best is None:
            return None
        if t_ms - best[0] >= self._interval_ms:
            return None
        return best[1]


class TestDollarDrawdown(unittest.TestCase):
    def test_simple_peak_to_trough(self):
        closes = [
            {"ts_ms": T0, "pnl_usd": 100.0},
            {"ts_ms": T0 + H, "pnl_usd": 100.0},   # peak 200
            {"ts_ms": T0 + 2 * H, "pnl_usd": -50.0},  # trough 150
        ]
        self.assertAlmostEqual(E.max_drawdown_usd(closes), 50.0)

    def test_never_positive_curve_is_defined(self):
        # The % version is undefined here (no positive peak); the
        # dollar version is just the lowest point.
        closes = [
            {"ts_ms": T0, "pnl_usd": -30.0},
            {"ts_ms": T0 + H, "pnl_usd": -70.0},
        ]
        self.assertAlmostEqual(E.max_drawdown_usd(closes), 100.0)

    def test_empty_closes(self):
        self.assertEqual(E.max_drawdown_usd([]), 0.0)

    def test_median_fill_notional(self):
        fills = [fill(sz=0.1), fill(sz=0.2), fill(sz=0.3)]
        # notionals 5000, 10000, 15000 -> median 10000
        self.assertAlmostEqual(E.median_fill_notional(fills), 10000.0)

    def test_threshold_is_five_times_median(self):
        fills = [fill(sz=0.1)]  # $5,000 notional
        self.assertAlmostEqual(E.dollar_dd_threshold_usd(fills), 25000.0)


class TestPercentGateWouldPassButDollarFails(unittest.TestCase):
    """The batch-57 regression: a wallet whose peak cumulative PnL
    is $10,000 and slides $1,000 reads as a 10% drawdown under the
    % gate (passes <30%) — but $1,000 is 10x its $100 median fill,
    so the dollar gate must fail it."""

    def test_regression(self):
        fills = []
        # 12 closes: +10000, -1000, then ten +10s. Holds 17h.
        pnls = ["10000", "-1000"] + ["10"] * 10
        for i, coin in enumerate(["BTC"] * 6 + ["ETH"] * 6):
            fills.append(fill(coin=coin, ts_ms=T0 + i * H, px=50000.0,
                              sz=0.002, direction="Open Long"))
        for i, (coin, pnl) in enumerate(zip(
                ["BTC"] * 6 + ["ETH"] * 6, pnls)):
            fills.append(fill(coin=coin, ts_ms=T0 + 12 * H + 5 * H + i * H,
                              px=50000.0, sz=0.002, direction="Close Long",
                              closed_pnl=pnl, fee="0"))
        res = E.screen_wallet_v2("W", "0xabc", fills, None, None,
                                 ranking())
        # % gate (v1 helper) passes: 1000/10000 = 10% < 30%.
        _, closes = E.fifo_pair(fills)
        self.assertLess(E._legacy_max_drawdown_pct(closes), 30.0)
        # Dollar gate fails: DD $1000 > 5 x $100 median fill.
        self.assertFalse(res["eligible"])
        self.assertTrue(any("dollar DD" in r for r in res["reasons"]))
        self.assertAlmostEqual(res["max_dd_usd"], 1000.0)
        self.assertAlmostEqual(res["dd_ratio_median_trades"], 10.0)


class TestFreshMarkout(unittest.TestCase):
    def test_positive_on_rising_prices(self):
        fills = [fill(ts_ms=T0 + i * 60_000, px=100.0, sz=1.0,
                      direction="Open Long") for i in range(5)]
        # 5m grid: close 101 at/after every fill + 600s.
        rows = [(T0 + i * 60_000, 101.0) for i in range(40)]
        out = E.fresh_markout(fills, FakeCache(rows).price_at_ms, 600)
        self.assertEqual(out["n_measurable"], 5)
        self.assertAlmostEqual(out["markout_bp"], 100.0)
        self.assertAlmostEqual(out["coverage"], 1.0)

    def test_unmeasurable_when_no_candles(self):
        fills = [fill()]
        out = E.fresh_markout(fills, FakeCache([]).price_at_ms, 600)
        self.assertEqual(out["n_measurable"], 0)
        self.assertIsNone(out["markout_bp"])
        self.assertEqual(out["coverage"], 0.0)


class TestLoadRanking(unittest.TestCase):
    def test_loads_w2_scores(self):
        data = {"scores_w2": {
            "Aaroh": {"markout_60s_bp": 3.07, "markout_60s_n": 41,
                      "markout_600s_bp": 4.83, "markout_600s_n": 48,
                      "markout_900s_bp": -0.46, "fills": 48}}}
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                        delete=False) as fh:
            json.dump(data, fh)
            path = fh.name
        try:
            out = E.load_markout_ranking(path)
        finally:
            os.unlink(path)
        self.assertAlmostEqual(out["Aaroh"]["markout_60s_bp"], 3.07)
        self.assertAlmostEqual(out["Aaroh"]["markout_600s_bp"], 4.83)
        self.assertEqual(out["Aaroh"]["fills_w2"], 48)

    def test_missing_file_is_empty(self):
        self.assertEqual(E.load_markout_ranking("/nonexistent/x.json"), {})


class TestScreenWalletV2(unittest.TestCase):
    def _eligible_fills(self):
        fills = []
        fills += long_round_trips("BTC", 15, pnl="100", fee="1", sz=0.1)
        fills += long_round_trips("ETH", 15, pnl="100", fee="1", sz=0.1,
                                  start_ms=T0 + 40 * H)
        return fills

    def test_eligible_wallet(self):
        res = E.screen_wallet_v2("W", "0xabc", self._eligible_fills(),
                                 None, None, ranking())
        self.assertTrue(res["eligible"], res["reasons"])
        self.assertEqual(res["n_fills"], 60)
        self.assertEqual(res["n_closes"], 30)
        self.assertAlmostEqual(res["max_dd_usd"], 0.0)
        self.assertAlmostEqual(res["median_hold_h"], 20.0, places=1)
        self.assertAlmostEqual(res["top_coin_share"], 0.5)

    def test_ranking_negative_60s_fails(self):
        res = E.screen_wallet_v2("W", "0xabc", self._eligible_fills(),
                                 None, None, ranking(m60=-1.0))
        self.assertFalse(res["eligible"])
        self.assertTrue(any("60s markout" in r for r in res["reasons"]))

    def test_ranking_negative_600s_fails(self):
        res = E.screen_wallet_v2("W", "0xabc", self._eligible_fills(),
                                 None, None, ranking(m600=-2.0))
        self.assertFalse(res["eligible"])
        self.assertTrue(any("10min markout" in r for r in res["reasons"]))

    def test_missing_ranking_fails(self):
        res = E.screen_wallet_v2("W", "0xabc", self._eligible_fills(),
                                 None, None, {})
        self.assertFalse(res["eligible"])
        self.assertTrue(any("no batch-57" in r for r in res["reasons"]))

    def test_fresh_600s_negative_fails_when_measurable(self):
        # 25 long opens on falling prices -> negative fresh 600s.
        fills = [fill(ts_ms=T0 + i * 60_000, px=100.0, sz=1.0,
                      direction="Open Long", tid=i) for i in range(25)]
        rows = [(T0 + i * 60_000, 99.0) for i in range(60)]
        res = E.screen_wallet_v2("W", "0xabc", fills,
                                 FakeCache(rows), None, ranking())
        self.assertTrue(any("fresh 10min markout" in r
                            for r in res["reasons"]))

    def test_fresh_600s_not_measurable_is_flag_not_fail(self):
        # Fewer than 20 measurable fills: the recency check is
        # flagged, and eligibility rests on the ranking alone.
        fills = [fill(ts_ms=T0 + i * 60_000, px=100.0, sz=1.0,
                      direction="Open Long", tid=i) for i in range(5)]
        rows = [(T0 + i * 60_000, 99.0) for i in range(60)]
        res = E.screen_wallet_v2("W", "0xabc", fills,
                                 FakeCache(rows), None, ranking())
        self.assertFalse(any("fresh 10min markout" in r
                             for r in res["reasons"]))
        self.assertTrue(any("not measurable" in f for f in res["flags"]))

    def test_short_hold_fails(self):
        fills = []
        fills += short_hold_round_trips("BTC", 15, hold_h=1, pnl="100",
                                        fee="1", sz=0.1)
        fills += short_hold_round_trips("ETH", 15, hold_h=1, pnl="100",
                                        fee="1", sz=0.1,
                                        start_ms=T0 + 40 * H)
        res = E.screen_wallet_v2("W", "0xabc", fills, None, None,
                                 ranking())
        self.assertFalse(res["eligible"])
        self.assertTrue(any("median hold" in r for r in res["reasons"]))

    def test_too_few_fills_fails(self):
        res = E.screen_wallet_v2("W", "0xabc", [fill()], None, None,
                                 ranking())
        self.assertFalse(res["eligible"])
        self.assertTrue(any("only 1 fills" in r for r in res["reasons"]))

    def test_single_coin_concentration_fails(self):
        fills = long_round_trips("BTC", 30, pnl="100", fee="1", sz=0.1)
        res = E.screen_wallet_v2("W", "0xabc", fills, None, None,
                                 ranking())
        self.assertFalse(res["eligible"])
        self.assertTrue(any("BTC is 100%" in r for r in res["reasons"]))


class TestBookReexport(unittest.TestCase):
    def test_simulate_one_long_round_trip(self):
        # Bars flat at 50000 until the exit hour, then flat at 51000,
        # so both legs pass the 0.1% slippage cap and touch.
        rows = []
        for i in range(10):
            px = 50000.0 if i <= 5 else 51000.0
            rows.append({"t": T0 + i * H, "o": px, "h": px + 100.0,
                         "l": px - 100.0, "c": px + 50.0})
        df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c"])
        candles = {"BTC": df, "ETH": df, "HYPE": df}
        rts = [{"coin": "BTC", "side": 1, "entry_px": 50000.0,
                "entry_ts_ms": T0, "exit_px": 51000.0,
                "exit_ts_ms": T0 + 5 * H, "hold_s": 5 * 3600,
                "matched_sz": 0.1}]
        trades = B.simulate(rts, candles, T0 + 10 * H)
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0]["status"], "filled")
        # Leader edge +$20.00, follower net +$20.00 - $0.30 fees.
        self.assertAlmostEqual(trades[0]["leader_edge_usd"], 20.0)
        self.assertAlmostEqual(trades[0]["follower_net_usd"], 19.70)


def _trade(status, follower_net, fees, edge=10.0, gap=None):
    return {"coin": "BTC", "side": 1, "entry_ts_ms": T0,
            "exit_ts_ms": T0 + H, "leader_entry_px": 50000.0,
            "leader_exit_px": 51000.0, "follower_entry_px": 50000.0,
            "follower_exit_px": 51000.0, "status": status,
            "miss_reason": None, "leader_edge_usd": edge,
            "follower_net_usd": follower_net,
            "gap_usd": edge - follower_net if gap is None else gap,
            "fees_usd": fees}


class TestGapLedgerSplit(unittest.TestCase):
    def test_split_filled_exit_missed_entry_missed(self):
        trades = [
            _trade("filled", 19.70, 0.30),
            _trade("exit-missed", 10.00, 0.15),
            _trade("entry-missed", 0.0, 0.0),
        ]
        split = G.split_realized_unrealized(trades)
        # Realized: 19.70 (filled) - 0.15 (exit-missed entry fee).
        self.assertAlmostEqual(split["realized_net_usd"], 19.55)
        # Unrealized: exit-missed MTM 10.00 + 0.15 fee stripped back.
        self.assertAlmostEqual(split["unrealized_mtm_usd"], 10.15)
        self.assertEqual(split["n_open_lots"], 1)
        s = G.summarize(trades)
        # Invariant: realized + unrealized == blended book net.
        self.assertAlmostEqual(
            s["realized_net_usd"] + s["unrealized_mtm_usd"],
            s["book_net_blended_usd"])
        self.assertNotIn("book_net_usd", s)

    def test_gate_pass(self):
        trades = [_trade("filled", 9.70, 0.30) for _ in range(100)]
        s = G.summarize(trades)
        self.assertAlmostEqual(s["realized_net_usd"], 970.0)
        self.assertAlmostEqual(s["median_gap_share"], 0.03)
        v = G.gate_verdict(s)
        self.assertEqual(v["verdict"], "PASS")

    def test_gate_fail_when_only_mtm_is_positive(self):
        # 99 filled losers + 1 exit-missed trade whose MTM makes the
        # BLENDED book positive — the v2 gate must still FAIL on the
        # realized basis. This is the batch-57 trap.
        trades = [_trade("filled", -1.0, 0.30) for _ in range(99)]
        trades.append(_trade("exit-missed", 200.0, 0.15))
        s = G.summarize(trades)
        self.assertGreater(s["book_net_blended_usd"], 0)
        self.assertLess(s["realized_net_usd"], 0)
        v = G.gate_verdict(s)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any("realized" in r for r in v["reasons"]))

    def test_gate_inconclusive_below_100(self):
        trades = [_trade("filled", 9.70, 0.30) for _ in range(99)]
        v = G.gate_verdict(G.summarize(trades))
        self.assertEqual(v["verdict"], "INCONCLUSIVE")

    def test_gate_fail_on_gap_share(self):
        # Follower captures nothing (all entry-missed): gap = edge.
        trades = [_trade("entry-missed", 0.0, 0.0) for _ in range(100)]
        v = G.gate_verdict(G.summarize(trades))
        self.assertEqual(v["verdict"], "FAIL")

    def test_summarize_window(self):
        trades = [_trade("filled", 9.70, 0.30) for _ in range(10)]
        trades[0]["entry_ts_ms"] = T0 - H
        w = G.summarize_window(trades, T0, T0 + 2 * H)
        self.assertEqual(w["n"], 9)


class TestFetchPaged(unittest.TestCase):
    def test_dedupes_by_tid_across_chunks(self):
        calls = []

        def fake_post(payload):
            calls.append(payload)
            lo = payload["startTime"]
            return [fill(ts_ms=lo, tid=1), fill(ts_ms=lo + 1000, tid=2)]

        with mock.patch.object(RB, "api_post", side_effect=fake_post):
            res = RB.fetch_fills_paged("0xabc", T0, T0 + 20 * 24 * H)
        # 2 chunks (10 days each), same tids -> deduped to 2 fills.
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(res["fills"]), 2)
        self.assertEqual(res["meta"]["chunks"], 2)
        self.assertEqual(res["meta"]["errors"], [])

    def test_subdivides_chunk_hitting_cap(self):
        def fake_post(payload):
            lo, hi = payload["startTime"], payload["endTime"]
            if hi - lo == 10 * 24 * H:
                return [fill(ts_ms=lo + i, tid=i) for i in range(2000)]
            # Distinct tids per half (keyed off the chunk start).
            return [fill(ts_ms=lo + i, tid=int(lo) + i)
                    for i in range(10)]

        with mock.patch.object(RB, "api_post", side_effect=fake_post):
            res = RB.fetch_fills_paged("0xabc", T0, T0 + 10 * 24 * H)
        self.assertEqual(res["meta"]["subdivisions"], 1)
        self.assertEqual(len(res["fills"]), 20)

    def test_records_chunk_errors_and_continues(self):
        def fake_post(payload):
            raise RuntimeError("boom")

        with mock.patch.object(RB, "api_post", side_effect=fake_post):
            res = RB.fetch_fills_paged("0xabc", T0, T0 + 10 * 24 * H)
        self.assertEqual(res["fills"], [])
        self.assertEqual(len(res["meta"]["errors"]), 1)

    def test_wallet_fallback_to_userfills(self):
        def fake_post(payload):
            if payload["type"] == "userFillsByTime":
                raise RuntimeError("unsupported type")
            return [fill(ts_ms=T0 + 1000, tid=7)]

        with mock.patch.object(RB, "api_post", side_effect=fake_post):
            res = RB.fetch_wallet_fills("0xabc", T0, T0 + 10 * 24 * H)
        self.assertTrue(res["fallback_userfills"])
        self.assertEqual(len(res["fills"]), 1)

    def test_fill_key_falls_back_without_tid(self):
        f1 = fill(ts_ms=T0, tid=None)
        f2 = dict(f1)
        self.assertEqual(RB._fill_key(f1), RB._fill_key(f2))
        f3 = fill(ts_ms=T0 + 1, tid=None)
        self.assertNotEqual(RB._fill_key(f1), RB._fill_key(f3))


if __name__ == "__main__":
    unittest.main()
