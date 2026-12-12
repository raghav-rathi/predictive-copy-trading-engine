"""Unit tests for winner_coin_split. Synthetic only: no network,
no data/ cache.

Run from repo root:
    python3 -m unittest strategies.winner_coin_split.test_winner_coin_split
"""

import unittest

import pandas as pd

from strategies.winner_coin_split import coin_split as cs
from strategies.winner_coin_split import risk as cfg

COINS = ["BTC", "ETH", "HYPE"]
SLUGS = ("day_of_week_effect", "hammer")


def trades(rows):
    """rows: (slug, coin, net) -> tagged trade frame (gross=net+fee)."""
    return pd.DataFrame([{
        "underlying": slug, "coin": coin, "net_pnl": float(net),
        "gross_pnl": float(net) + 1.0, "fees_usd": 1.0,
    } for slug, coin, net in rows])


# BTC +30, ETH +10, HYPE -5 pooled; every LOCO book positive.
BROAD = trades([
    ("day_of_week_effect", "BTC", 50.0), ("hammer", "BTC", -20.0),
    ("day_of_week_effect", "ETH", 30.0), ("hammer", "ETH", -20.0),
    ("day_of_week_effect", "HYPE", -15.0), ("hammer", "HYPE", 10.0),
])
# One coin carries everything: BTC +100, ETH -10, HYPE -10.
CONCENTRATED = trades([
    ("day_of_week_effect", "BTC", 100.0),
    ("day_of_week_effect", "ETH", -10.0),
    ("hammer", "HYPE", -10.0),
])


class TestTradeMetrics(unittest.TestCase):
    def test_metrics_and_pf(self):
        m = cs.trade_metrics(BROAD)
        self.assertEqual(m["trades"], 6)
        self.assertAlmostEqual(m["net_pnl_usd"], 35.0)
        self.assertAlmostEqual(m["gross_pnl_usd"], 41.0)
        self.assertAlmostEqual(m["total_fees_usd"], 6.0)
        self.assertAlmostEqual(m["expectancy_usd"], 35.0 / 6)
        self.assertAlmostEqual(m["profit_factor"], 90.0 / 55.0)
        self.assertTrue(m["net_positive"])

    def test_empty_is_safe(self):
        m = cs.trade_metrics(BROAD.iloc[0:0])
        self.assertEqual(m["trades"], 0)
        self.assertEqual(m["net_pnl_usd"], 0.0)
        self.assertFalse(m["net_positive"])

    def test_profit_factor_edges(self):
        self.assertEqual(cs.profit_factor([5.0, 5.0]), float("inf"))
        self.assertEqual(cs.profit_factor([-5.0]), 0.0)
        self.assertEqual(cs.profit_factor([]), 0.0)


class TestPartitions(unittest.TestCase):
    def test_per_coin_partitions_exactly(self):
        coins = cs.per_coin(BROAD, COINS)
        self.assertAlmostEqual(coins["BTC"]["net_pnl_usd"], 30.0)
        self.assertAlmostEqual(coins["ETH"]["net_pnl_usd"], 10.0)
        self.assertAlmostEqual(coins["HYPE"]["net_pnl_usd"], -5.0)
        check = cs.partition_check(BROAD, COINS)
        self.assertTrue(check["partitions_exactly"])
        self.assertEqual(check["slice_trades_sum"], 6)

    def test_per_slug_coin_cells(self):
        cells = cs.per_slug_coin(BROAD, SLUGS, COINS)
        self.assertEqual(len(cells), 6)
        self.assertAlmostEqual(
            cells["day_of_week_effect|BTC"]["net_pnl_usd"], 50.0)
        self.assertAlmostEqual(cells["hammer|HYPE"]["net_pnl_usd"], 10.0)
        self.assertAlmostEqual(
            sum(m["net_pnl_usd"] for m in cells.values()), 35.0)

    def test_leave_one_coin_out(self):
        loco = cs.leave_one_coin_out(BROAD, COINS)
        self.assertAlmostEqual(loco["excl_BTC"]["net_pnl_usd"], 5.0)
        self.assertAlmostEqual(loco["excl_ETH"]["net_pnl_usd"], 25.0)
        self.assertAlmostEqual(loco["excl_HYPE"]["net_pnl_usd"], 40.0)
        self.assertEqual(loco["excl_BTC"]["trades"], 4)

    def test_missing_tags_raise(self):
        bad = pd.DataFrame({"net_pnl": [1.0]})
        with self.assertRaises(ValueError):
            cs.per_coin(bad, COINS)


class TestGate(unittest.TestCase):
    def _gate(self, frame):
        return cs.evaluate_gate(cs.per_coin(frame, COINS),
                                cs.leave_one_coin_out(frame, COINS))

    def test_broad_book_passes(self):
        gate = self._gate(BROAD)
        self.assertEqual(gate["coins_net_positive"], 2)
        self.assertTrue(gate["all_leave_one_coin_out_positive"])
        self.assertTrue(gate["passes"])

    def test_single_coin_book_fails(self):
        gate = self._gate(CONCENTRATED)
        self.assertEqual(gate["coins_net_positive"], 1)
        self.assertFalse(gate["all_leave_one_coin_out_positive"])
        self.assertFalse(gate["passes"])

    def test_two_coins_positive_but_loco_fails(self):
        # BTC +100, ETH +1, HYPE -50: 2/3 positive, excl_BTC = -49.
        frame = trades([("hammer", "BTC", 100.0), ("hammer", "ETH", 1.0),
                        ("hammer", "HYPE", -50.0)])
        gate = self._gate(frame)
        self.assertTrue(gate["at_least_2_of_3_coins_positive"])
        self.assertFalse(gate["all_leave_one_coin_out_positive"])
        self.assertFalse(gate["passes"])

    def test_empty_fails_closed(self):
        gate = cs.evaluate_gate({}, {})
        self.assertFalse(gate["passes"])


class TestRiskConstants(unittest.TestCase):
    def test_window_and_costs(self):
        self.assertEqual(cfg.START_MS, 1773525600000)
        self.assertEqual(cfg.END_MS, 1797084000000)
        # 9bp haircut RT vs 11bp taker RT, per-side fee+slippage.
        for haircut, taker in ((cfg.RISK_DOWE_HAIRCUT, cfg.RISK_DOWE_TAKER),
                               (cfg.RISK_HAMMER_HAIRCUT, cfg.RISK_HAMMER_TAKER)):
            self.assertAlmostEqual(
                2 * (haircut.fee_rate + haircut.slippage_rate), 0.0009)
            self.assertAlmostEqual(
                2 * (taker.fee_rate + taker.slippage_rate), 0.0011)


if __name__ == "__main__":
    unittest.main()
