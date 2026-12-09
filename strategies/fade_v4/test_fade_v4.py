"""Unit tests for fade_v4. No network: all HTTP is mocked.

Run: python3 -m unittest discover -s strategies/fade_v4 -t .

v4 delta vs v3 pinned here: the widened universe (15 vaults +
top-80 leaderboard wallets by month volume, 95 wallets), the
sim window extended to 2026-12-09 14:00 UTC, and the same
non-overlapping screen. Mechanics (dir-based fill signing, the
capped book, the dual gate) are inherited from fade_v3/v2 and
re-tested at the seams: the side-"A" sign regression test and
both cap tests run against the v4 re-exports.
"""

import json
import unittest

import numpy as np
import pandas as pd

from strategies.fade_loser_book import eligibility as flb
from strategies.fade_v4 import book as book_mod
from strategies.fade_v4 import eligibility as elig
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
        # 2026-12-09 14:00 = 1796824800.
        self.assertEqual(elig.SCREEN_START_MS, 1787234400000)
        self.assertEqual(elig.SCREEN_END_MS, 1795010400000)
        self.assertEqual(elig.SIM_START_MS, 1795010400000)
        self.assertEqual(elig.SIM_END_MS, 1796824800000)

    def test_screen_is_90_days_and_ends_at_sim_start(self):
        self.assertEqual(elig.SCREEN_END_MS - elig.SCREEN_START_MS,
                         90 * 24 * 3600 * 1000)
        self.assertEqual(elig.SCREEN_END_MS, elig.SIM_START_MS)

    def test_sim_is_21_days(self):
        self.assertEqual(elig.SIM_END_MS - elig.SIM_START_MS,
                         21 * 24 * 3600 * 1000)

    def test_universe_constants(self):
        # v4 delta: top-80 leaderboard (v3: top-40), 15 vaults.
        self.assertEqual(elig.LEADERBOARD_N, 80)
        self.assertEqual(len(mu_fetch.load_vault_wallets()), 15)


# ------------------------------------------------------------- universe ---

class TestUniverse(unittest.TestCase):

    def _lb_rows(self, n=100):
        rows = []
        for i in range(n):
            rows.append({
                "ethAddress": f"0x{i:040x}",
                "displayName": None,
                "windowPerformances": [
                    ["month", {"pnl": str(i * 100),
                               "roi": "0.01",
                               "vlm": str((n - i) * 1000)}]],
            })
        return rows

    def test_rank_by_month_volume_not_pnl(self):
        # Highest month volume first, regardless of PnL order.
        rows = self._lb_rows()
        ranked = mu_fetch.rank_leaderboard_wallets(
            rows, top_n=80, period="month", metric="vlm")
        self.assertEqual(len(ranked), 80)
        # Row 0 has the highest vlm (n*1000) and the lowest pnl.
        self.assertEqual(ranked[0][1], "0x" + "0" * 40)
        self.assertEqual(ranked[-1][1], "0x" + format(79, "040x"))

    def test_rank_excludes_vault_addresses(self):
        rows = self._lb_rows()
        vault_addr = rows[0]["ethAddress"]
        ranked = mu_fetch.rank_leaderboard_wallets(
            rows, top_n=80, period="month", metric="vlm",
            exclude_addresses={vault_addr})
        self.assertEqual(len(ranked), 80)
        self.assertNotIn(vault_addr, [a for _, a in ranked])

    def test_vault_universe_is_fifteen_unique(self):
        vaults = mu_fetch.load_vault_wallets()
        self.assertEqual(len(vaults), 15)
        self.assertEqual(len({a for _, a in vaults}), 15)

    def test_build_universe_is_95_wallets(self):
        rows = self._lb_rows()
        info = mu_fetch.build_universe(top_leaderboard=80,
                                       leaderboard_rows=rows)
        self.assertEqual(len(info["vaults"]), 15)
        self.assertEqual(len(info["leaderboard"]), 80)
        self.assertEqual(len(info["universe"]), 95)
        self.assertIsNone(info["leaderboard_error"])


# ------------------------------------------------------- fill signing ---

class TestFillSigning(unittest.TestCase):
    """The batch-57 sign correction, re-tested at the v4 seam."""

    def test_side_a_pairs_only_with_sell_dirs(self):
        # side "A" is the ASK side: the user sold.
        self.assertEqual(elig.fill_signed(
            raw_fill(side="A", direction="Close Long")), -1)
        self.assertEqual(elig.fill_signed(
            raw_fill(side="A", direction="Open Short")), -1)
        self.assertEqual(elig.fill_signed(
            raw_fill(side="B", direction="Open Long")), +1)
        self.assertEqual(elig.fill_signed(
            raw_fill(side="B", direction="Close Short")), +1)

    def test_side_fallback_uses_corrected_mapping(self):
        # Directionless dir falls back to side: A = sell (-1).
        self.assertEqual(elig.fill_signed(
            raw_fill(side="A", direction="Settlement")), -1)
        self.assertEqual(elig.fill_signed(
            raw_fill(side="B", direction="Settlement")), +1)

    def test_parse_fill_dir_shape_matches(self):
        f = elig.parse_fill_dir(
            raw_fill(coin="ETH", px="1500", sz="0.5", side="A",
                     time=123, start="1.0", closed="2.0", fee="0.1",
                     direction="Close Long"))
        self.assertEqual(f["coin"], "ETH")
        self.assertEqual(f["signed"], -1)
        self.assertEqual(f["time"], 123)
        self.assertEqual(f["startPosition"], 1.0)

    def test_maker_close_long_closes_fade_lot(self):
        # Regression: a leader "Close Long" with side "A" must CLOSE
        # the fade lot opened by its "Open Long" — the batch-57
        # parser (side "A" = buy) opened a second lot instead.
        t0 = elig.SIM_START_MS
        candles = {"BTC": candle_df(wide_bars(t0))}
        index = book_mod.CandleIndex(candles)
        fills = [
            raw_fill(time=t0, direction="Open Long", side="B",
                     start="0.0", tid=1),
            raw_fill(time=t0 + 3600000, direction="Close Long",
                     side="A", start="0.01", tid=2),
        ]
        summary, trades, lots = book_mod.simulate_fade(
            "w", fills, index, elig.SIM_START_MS, elig.SIM_END_MS)
        self.assertEqual(summary["n_trades"], 1)
        self.assertEqual(summary["open_lots"], 0)
        self.assertEqual(summary["counters"]["exits_skipped_no_lot"], 0)


# ------------------------------------------------------------ the book ---

class TestBookCaps(unittest.TestCase):
    """The v3 caps, re-tested through the v4 re-exports."""

    def test_open_lot_cap_binds_at_fifty(self):
        t0 = elig.SIM_START_MS
        candles = {"BTC": candle_df(wide_bars(t0, n=400))}
        index = book_mod.CandleIndex(candles)
        # 60 opens, no closes: the book must stop at 50 open lots.
        fills = [raw_fill(time=t0 + i * 3600000, direction="Open Long",
                          side="B", start="0.0", tid=i + 1)
                 for i in range(60)]
        summary, trades, lots = book_mod.simulate_fade(
            "w", fills, index, elig.SIM_START_MS, elig.SIM_END_MS)
        self.assertEqual(summary["counters"]["entries_filled"], 50)
        self.assertEqual(
            summary["counters"]["entries_capped_open_lots"], 10)
        self.assertEqual(summary["open_lots"], 50)

    def test_wallet_share_cap_throttles_the_dominant_wallet(self):
        t0 = elig.SIM_START_MS
        candles = {"BTC": candle_df(wide_bars(t0, n=400))}
        index = book_mod.CandleIndex(candles)
        # Four wallets, each opening in turn; the dominant wallet's
        # later entries must be capped at 25% once the book warms up.
        wallet_fills = {}
        for wi, label in enumerate(["a", "b", "c", "d"]):
            wallet_fills[label] = [
                raw_fill(time=t0 + (4 * i + wi) * 3600000,
                         direction="Open Long", side="B",
                         start="0.0", tid=100 * wi + i + 1)
                for i in range(20)]
        combined, per_wallet, trades, lots, ex_top = (
            book_mod.simulate_book(wallet_fills, index,
                                   elig.SIM_START_MS, elig.SIM_END_MS))
        capped = sum(s["counters"]["entries_capped_wallet_share"]
                     for s in per_wallet)
        self.assertGreater(capped, 0)
        # No wallet exceeds 25% of entries by more than the warm-up
        # allowance (8 entries before the cap activates).
        total = sum(s["counters"]["entries_filled"] for s in per_wallet)
        for s in per_wallet:
            self.assertLessEqual(
                s["counters"]["entries_filled"],
                0.25 * total + 8)

    def test_ex_top_wallet_net(self):
        t0 = elig.SIM_START_MS
        candles = {"BTC": candle_df(wide_bars(t0, n=400))}
        index = book_mod.CandleIndex(candles)
        # Two wallets with known, opposite books: the ex-top net
        # must equal the combined net minus the top wallet's net.
        wallet_fills = {
            "a": [raw_fill(time=t0, direction="Open Long", side="B",
                           start="0.0", tid=1),
                  raw_fill(time=t0 + 3600000, direction="Close Long",
                           side="A", start="0.01", tid=2)],
            "b": [raw_fill(time=t0, direction="Open Short", side="A",
                           start="0.0", tid=3),
                  raw_fill(time=t0 + 3600000, direction="Close Short",
                           side="B", start="-0.01", tid=4)],
        }
        combined, per_wallet, trades, lots, ex_top = (
            book_mod.simulate_book(wallet_fills, index,
                                   elig.SIM_START_MS, elig.SIM_END_MS))
        self.assertEqual(ex_top["n_trades"],
                         combined["n_trades"] - ex_top["top_wallet_n_trades"])
        self.assertAlmostEqual(
            ex_top["net"],
            combined["net"] - ex_top["top_wallet_net"], places=9)

    def test_simulate_fade_smoke(self):
        t0 = elig.SIM_START_MS
        candles = {"BTC": candle_df(wide_bars(t0))}
        index = book_mod.CandleIndex(candles)
        fills = [raw_fill(time=t0, direction="Open Long", side="B",
                          start="0.0", tid=1)]
        summary, trades, lots = book_mod.simulate_fade(
            "w", fills, index, elig.SIM_START_MS, elig.SIM_END_MS)
        self.assertEqual(summary["n_trades"], 0)
        self.assertEqual(summary["open_lots"], 1)

    def test_constants_match_spec(self):
        self.assertEqual(book_mod.NOTIONAL_USD, 500.0)
        self.assertAlmostEqual(book_mod.MAKER_FEE_RATE, 0.00015, places=12)
        self.assertEqual(book_mod.MAX_OPEN_LOTS, 50)
        self.assertEqual(book_mod.MAX_WALLET_SHARE, 0.25)


# ------------------------------------------------------- leaderboard ---

class TestCurlTransport(unittest.TestCase):
    """The curl info-API transport (urllib drops mid-read on this VM)."""

    def test_post_info_curl_parses_list(self):
        from unittest import mock

        payload = json.dumps([{"t": 1, "o": "1"}])
        proc = mock.Mock(returncode=0, stdout=payload, stderr="")
        with mock.patch("subprocess.run", return_value=proc) as m:
            rows = elig.post_info_curl(
                {"type": "candleSnapshot", "req": {"coin": "BTC"}})
        self.assertEqual(rows, [{"t": 1, "o": "1"}])
        sent = json.loads(m.call_args.args[0][-1])
        self.assertEqual(sent["type"], "candleSnapshot")

    def test_post_info_curl_retries_then_raises(self):
        from unittest import mock

        proc = mock.Mock(returncode=7, stdout="", stderr="failed")
        with mock.patch("subprocess.run", return_value=proc):
            with self.assertRaises(RuntimeError):
                elig.post_info_curl({"type": "candleSnapshot"})

    def test_post_info_curl_rejects_non_list(self):
        from unittest import mock

        proc = mock.Mock(returncode=0, stdout='{"error": "x"}', stderr="")
        with mock.patch("subprocess.run", return_value=proc):
            with self.assertRaises(RuntimeError):
                elig.post_info_curl({"type": "candleSnapshot"})

    def test_post_info_curl_null_is_empty_list(self):
        # The info API returns literal JSON `null` for some valid
        # empty ranges (observed on a subdivided userFillsByTime
        # range) — that is "no data", not an error.
        from unittest import mock

        proc = mock.Mock(returncode=0, stdout="null", stderr="")
        with mock.patch("subprocess.run", return_value=proc):
            self.assertEqual(
                elig.post_info_curl({"type": "userFillsByTime"}), [])

    def test_call_with_retries_recovers(self):
        from strategies.fade_v4 import run_backtest as rb

        calls = {"n": 0}

        def flaky():
            calls["n"] += 1
            if calls["n"] < 3:
                raise ValueError("dropped")
            return "ok"

        self.assertEqual(rb.call_with_retries(flaky), "ok")
        self.assertEqual(calls["n"], 3)

    def test_call_with_retries_raises_after_three(self):
        from strategies.fade_v4 import run_backtest as rb

        with self.assertRaises(ValueError):
            rb.call_with_retries(lambda: (_ for _ in ()).throw(
                ValueError("always")))

    def test_fetch_fills_paged_curl_subdivides_and_dedups(self):
        from unittest import mock

        def fake_post(payload):
            lo, hi = payload["startTime"], payload["endTime"]
            # First 30-day chunk returns exactly 2000 fills (forces
            # subdivision); halves return 10 fills each, one shared
            # tid to prove dedup.
            if hi - lo > 3600 * 1000 and payload.get("startTime") == 1000:
                return [{"tid": i, "coin": "BTC", "time": 1000 + i,
                         "px": "1", "sz": "1"} for i in range(2000)]
            return [{"tid": 1, "coin": "BTC", "time": lo + 1,
                     "px": "1", "sz": "1"},
                    {"tid": 2, "coin": "BTC", "time": lo + 2,
                     "px": "1", "sz": "1"}]

        with mock.patch.object(elig, "post_info_curl",
                               side_effect=fake_post):
            fills, meta = elig.fetch_fills_paged_budgeted_curl(
                "0x" + "a" * 40, 1000, 1000 + 30 * 24 * 3600 * 1000,
                sleep_s=0)
        # Subdivision happened (the 2000-fill chunk split in half),
        # and the shared tid=1 dedups across the two halves.
        self.assertGreater(meta["subdivisions"], 0)
        tids = [f["tid"] for f in fills]
        self.assertEqual(len(tids), len(set(tids)))
        self.assertEqual([f["time"] for f in fills],
                         sorted(f["time"] for f in fills))
        self.assertFalse(meta["budget_exceeded"])

    def test_fetch_fills_paged_curl_budget_exceeded(self):
        from unittest import mock

        def fake_post(payload):
            return [{"tid": 1, "coin": "BTC", "time": 1,
                     "px": "1", "sz": "1"}]

        with mock.patch.object(elig, "post_info_curl",
                               side_effect=fake_post):
            fills, meta = elig.fetch_fills_paged_budgeted_curl(
                "0x" + "a" * 40, 1000, 1000 + 90 * 24 * 3600 * 1000,
                sleep_s=0, max_calls=2)
        self.assertTrue(meta["budget_exceeded"])
        self.assertEqual(meta["calls"], 2)


class TestLeaderboardFetch(unittest.TestCase):
    """The curl-first leaderboard fetch (urllib drops the ~39MB
    dump mid-read on this VM)."""

    def test_curl_fetch_parses_rows(self):
        from unittest import mock

        from strategies.fade_v4 import run_backtest as rb

        payload = json.dumps({"leaderboardRows": [
            {"ethAddress": "0x" + "a" * 40, "displayName": None,
             "windowPerformances": [
                 ["month", {"pnl": "1", "roi": "0.01",
                            "vlm": "1000"}]]}]})
        proc = mock.Mock(returncode=0, stdout=payload, stderr="")
        with mock.patch("subprocess.run", return_value=proc) as m:
            rows = rb.fetch_leaderboard_rows_robust()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["ethAddress"], "0x" + "a" * 40)
        m.assert_called_once()

    def test_curl_failure_falls_back_to_urllib(self):
        from unittest import mock

        from strategies.fade_v4 import run_backtest as rb

        rows = [{"ethAddress": "0x" + "b" * 40}]
        proc = mock.Mock(returncode=7, stdout="", stderr="failed")
        with mock.patch("subprocess.run", return_value=proc), \
                mock.patch.object(mu_fetch, "fetch_leaderboard_rows",
                                  return_value=rows) as fb:
            got = rb.fetch_leaderboard_rows_robust()
        self.assertEqual(got, rows)
        fb.assert_called_once()


# ----------------------------------------------------------- screening ---

class TestScreening(unittest.TestCase):

    def test_dual_gate_needs_both(self):
        idx = ConstPriceIndex({"BTC": 50000.0})
        base = [raw_fill(time=1787234400000 + i * 3600000,
                         direction="Open Long", side="B", start="0.0",
                         closed="0.0", fee="0.0", tid=i + 1)
                for i in range(60)]
        parsed = [elig.parse_fill_dir(f) for f in base]
        # Markout None (no scored fills at the index price move)
        # + net zero: fails both gates.
        row = elig.screen_wallet_15m("w", parsed, idx, None,
                                     elig.SCREEN_START_MS)
        self.assertFalse(row["eligible"])
        self.assertFalse(row["gate_b_pnl_negative"])

    def test_screen_universe_decile(self):
        rows = [{"label": f"w{i}", "markout": -0.001 * i,
                 "gate_b_pnl_negative": True, "floors_pass": True,
                 "net_pnl": -100.0, "n_fills": 100,
                 "median_hold_ms": 7200000, "markout_n_scored": 20,
                 "markout_n_skipped": 0, "markout_n_in_window": 20,
                 "markout_window_start_ms": 0, "markout_horizon_ms": 0,
                 "gate_a_bottom_decile": False}
                for i in range(10)]
        out, threshold = elig.screen_universe(rows)
        # Bottom decile over 10 wallets admits exactly 1.
        self.assertEqual(
            sum(1 for r in out if r["gate_a_bottom_decile"]), 1)
        self.assertEqual(
            sum(1 for r in out if r["eligible"]), 1)
        self.assertLess(threshold, 0)

    def test_spearman_helpers(self):
        self.assertAlmostEqual(
            elig.spearman_rho([1, 2, 3], [1, 2, 3]), 1.0, places=9)
        self.assertAlmostEqual(
            elig.spearman_rho([1, 2, 3], [3, 2, 1]), -1.0, places=9)
        self.assertIsNone(elig.spearman_rho([1, 1, 1], [1, 2, 3]))


if __name__ == "__main__":
    unittest.main()
