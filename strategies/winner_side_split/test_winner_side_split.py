"""Unit tests for winner_side_split. Synthetic only: no network,
no data/ cache.

Run from repo root:
    python3 -m unittest strategies.winner_side_split.test_winner_side_split
"""

import unittest

import pandas as pd

from strategies.winner_side_split import risk as cfg
from strategies.winner_side_split import side_split as ss

SLUGS = ("day_of_week_effect", "hammer")


def trades(rows):
    """rows: (slug, side, net[, count]) -> tagged trade frame."""
    out = []
    for row in rows:
        slug, side, net = row[:3]
        count = row[3] if len(row) > 3 else 1
        out.extend([{
            "underlying": slug, "side": side, "net_pnl": float(net),
            "gross_pnl": float(net) + 1.0, "fees_usd": 1.0,
        }] * count)
    return pd.DataFrame(out)


# Both sides pooled positive; each slug has a >=30-trade positive side.
TWO_SIDED = trades([
    ("day_of_week_effect", "long", 2.0, 30),
    ("day_of_week_effect", "short", 1.0, 30),
    ("hammer", "long", 3.0, 30),
    ("hammer", "short", -1.0, 10),
])
# Longs carry everything; pooled shorts negative.
ONE_SIDED = trades([
    ("day_of_week_effect", "long", 5.0, 30),
    ("day_of_week_effect", "short", -2.0, 30),
    ("hammer", "long", 5.0, 30),
    ("hammer", "short", -2.0, 30),
])


class TestPartitions(unittest.TestCase):
    def test_per_side_partitions_exactly(self):
        sides = ss.per_side(TWO_SIDED)
        self.assertAlmostEqual(sides["long"]["net_pnl_usd"], 150.0)
        self.assertAlmostEqual(sides["short"]["net_pnl_usd"], 20.0)
        check = ss.partition_check(TWO_SIDED)
        self.assertTrue(check["partitions_exactly"])
        self.assertEqual(check["slice_trades_sum"], 100)

    def test_per_slug_side_cells(self):
        cells = ss.per_slug_side(TWO_SIDED, SLUGS)
        self.assertEqual(len(cells), 4)
        self.assertAlmostEqual(cells["hammer|short"]["net_pnl_usd"], -10.0)
        self.assertEqual(cells["hammer|short"]["trades"], 10)
        self.assertAlmostEqual(
            sum(m["net_pnl_usd"] for m in cells.values()), 170.0)

    def test_leave_one_side_out_is_opposite_side(self):
        loso = ss.leave_one_side_out(TWO_SIDED)
        sides = ss.per_side(TWO_SIDED)
        self.assertAlmostEqual(loso["excl_long"]["net_pnl_usd"],
                               sides["short"]["net_pnl_usd"])
        self.assertAlmostEqual(loso["excl_short"]["net_pnl_usd"],
                               sides["long"]["net_pnl_usd"])

    def test_metrics_gross_fees_pf(self):
        m = ss.trade_metrics(TWO_SIDED)
        self.assertAlmostEqual(m["gross_pnl_usd"], 270.0)
        self.assertAlmostEqual(m["total_fees_usd"], 100.0)
        self.assertAlmostEqual(m["profit_factor"], 180.0 / 10.0)
        self.assertAlmostEqual(m["win_rate"], 0.9)

    def test_empty_side_is_safe(self):
        only_long = trades([("hammer", "long", 5.0, 3)])
        sides = ss.per_side(only_long)
        self.assertEqual(sides["short"]["trades"], 0)
        self.assertFalse(sides["short"]["net_positive"])

    def test_unknown_side_raises(self):
        bad = trades([("hammer", "flat", 1.0)])
        with self.assertRaises(ValueError):
            ss.per_side(bad)

    def test_missing_tags_raise(self):
        bad = pd.DataFrame({"net_pnl": [1.0]})
        with self.assertRaises(ValueError):
            ss.per_side(bad)


class TestGate(unittest.TestCase):
    def _gate(self, frame):
        return ss.evaluate_gate(ss.per_side(frame),
                                ss.per_slug_side(frame, SLUGS), SLUGS)

    def test_two_sided_book_passes(self):
        gate = self._gate(TWO_SIDED)
        self.assertTrue(gate["both_sides_positive"])
        self.assertTrue(gate["each_slug_has_positive_side"])
        self.assertTrue(gate["passes"])

    def test_one_sided_book_fails(self):
        gate = self._gate(ONE_SIDED)
        self.assertFalse(gate["both_sides_positive"])
        self.assertTrue(gate["each_slug_has_positive_side"])
        self.assertFalse(gate["passes"])

    def test_thin_positive_side_fails_slug_condition(self):
        # Pooled both sides positive, but hammer's only positive
        # side has 10 trades (<30) and its >=30 side loses.
        frame = trades([
            ("day_of_week_effect", "long", 2.0, 30),
            ("day_of_week_effect", "short", 2.0, 30),
            ("hammer", "long", 1.0, 10),
            ("hammer", "short", -0.1, 30),
        ])
        gate = self._gate(frame)
        self.assertTrue(gate["both_sides_positive"])
        self.assertFalse(gate["slug_has_positive_side_30plus"]["hammer"])
        self.assertFalse(gate["passes"])

    def test_empty_fails_closed(self):
        gate = ss.evaluate_gate({}, {}, SLUGS)
        self.assertFalse(gate["passes"])


class TestRiskConstants(unittest.TestCase):
    def test_window_and_costs(self):
        self.assertEqual(cfg.START_MS, 1773525600000)
        self.assertEqual(cfg.END_MS, 1797170400000)
        for haircut, taker in ((cfg.RISK_DOWE_HAIRCUT, cfg.RISK_DOWE_TAKER),
                               (cfg.RISK_HAMMER_HAIRCUT, cfg.RISK_HAMMER_TAKER)):
            self.assertAlmostEqual(
                2 * (haircut.fee_rate + haircut.slippage_rate), 0.0009)
            self.assertAlmostEqual(
                2 * (taker.fee_rate + taker.slippage_rate), 0.0011)


if __name__ == "__main__":
    unittest.main()
