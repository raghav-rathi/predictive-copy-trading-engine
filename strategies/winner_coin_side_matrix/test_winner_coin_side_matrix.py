"""Synthetic tests for winner_coin_side_matrix. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_coin_side_matrix.coin_side_matrix import (
    analyze, cell_stats)

H = 3_600_000
START = 1773525600000


def frame(rows):
    """rows: list of (coin, side, net_pnl)."""
    n = len(rows)
    return pd.DataFrame({
        "coin": [r[0] for r in rows], "side": [r[1] for r in rows],
        "net_pnl": [r[2] for r in rows], "gross_pnl": [r[2] for r in rows],
        "fees_usd": [0.0] * n,
        "entry_t": [START + i * H for i in range(n)],
        "exit_t": [START + (i + 1) * H for i in range(n)]})


def broad_rows(per_cell=10, pnl=20.0):
    return [(c, s, pnl) for c in ("BTC", "ETH", "HYPE")
            for s in ("long", "short") for _ in range(per_cell)]


class TestCellStats(unittest.TestCase):
    def test_known_values(self):
        s = cell_stats(np.array([100.0, -50.0, 50.0, -25.0]))
        self.assertEqual(s["trades"], 4)
        self.assertAlmostEqual(s["net_pnl_usd"], 75.0)
        self.assertAlmostEqual(s["expectancy_usd"], 18.75)
        self.assertAlmostEqual(s["win_rate"], 0.5)
        self.assertAlmostEqual(s["profit_factor"], 2.0)

    def test_no_losses_pf_none_and_empty(self):
        self.assertIsNone(cell_stats(np.array([10.0]))["profit_factor"])
        s = cell_stats(np.array([]))
        self.assertEqual((s["trades"], s["net_pnl_usd"]), (0, 0.0))


class TestAnalyze(unittest.TestCase):
    def test_all_cells_positive_passes(self):
        a = analyze(frame(broad_rows()))
        self.assertEqual(a["gate"]["positive_cells"], 6)
        self.assertTrue(a["gate"]["passes"])
        self.assertEqual(a["cells"]["BTC"]["long"]["trades"], 10)
        self.assertAlmostEqual(a["coin_totals"]["ETH"]["net_pnl_usd"], 400.0)
        self.assertAlmostEqual(a["side_totals"]["short"]["net_pnl_usd"], 600.0)
        self.assertAlmostEqual(a["total_net_pnl_usd"], 1200.0)

    def test_four_positive_small_losers_passes(self):
        rows = broad_rows()
        rows = [(c, s, -5.0 if (c, s) in (("BTC", "short"),
                                          ("HYPE", "short")) else p)
                for c, s, p in rows]
        a = analyze(frame(rows))
        self.assertEqual(a["gate"]["positive_cells"], 4)
        self.assertLessEqual(
            a["gate"]["worst_cell_loss_share_of_pooled_net"], 0.25)
        self.assertTrue(a["gate"]["passes"])

    def test_three_positive_fails(self):
        rows = [(c, s, 20.0 if s == "long" else -5.0)
                for c, s, _ in broad_rows()]
        a = analyze(frame(rows))
        self.assertEqual(a["gate"]["positive_cells"], 3)
        self.assertFalse(a["gate"]["passes"])

    def test_one_cell_big_loss_fails_despite_five_positive(self):
        rows = broad_rows(per_cell=10, pnl=10.0)  # 5 cells +100 each
        rows = [(c, s, -40.0 if (c, s) == ("HYPE", "short") else p)
                for c, s, p in rows]  # that cell -400, pooled +100
        a = analyze(frame(rows))
        self.assertEqual(a["gate"]["positive_cells"], 5)
        self.assertGreater(
            a["gate"]["worst_cell_loss_share_of_pooled_net"], 0.25)
        self.assertFalse(a["gate"]["passes"])

    def test_side_values_long_short_and_case_normalized(self):
        rows = broad_rows(per_cell=5)
        rows += [("BTC", "Long", 10.0), ("BTC", "SHORT", 10.0),
                 ("BTC", "flat", 999.0)]
        a = analyze(frame(rows))
        self.assertEqual(a["cells"]["BTC"]["long"]["trades"], 6)
        self.assertEqual(a["cells"]["BTC"]["short"]["trades"], 6)
        self.assertEqual(a["unknown_side_trades"], 1)

    def test_cells_partition_pooled(self):
        rng = np.random.default_rng(3)
        rows = [(c, s, float(rng.normal(10, 50)))
                for c in ("BTC", "ETH", "HYPE")
                for s in ("long", "short") for _ in range(20)]
        a = analyze(frame(rows))
        cell_net = sum(a["cells"][c][s]["net_pnl_usd"]
                       for c in ("BTC", "ETH", "HYPE")
                       for s in ("long", "short"))
        self.assertAlmostEqual(cell_net, a["total_net_pnl_usd"])
        self.assertEqual(sum(a["coin_totals"][c]["trades"]
                             for c in ("BTC", "ETH", "HYPE")), 120)

    def test_too_few_fails_closed_and_empty(self):
        a = analyze(frame(broad_rows(per_cell=2)))  # 12 trades
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])
        self.assertFalse(analyze(frame([]))["gate"]["passes"])

    def test_negative_pooled_fails(self):
        a = analyze(frame(broad_rows(pnl=-20.0)))
        self.assertEqual(a["gate"]["positive_cells"], 0)
        self.assertFalse(a["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
