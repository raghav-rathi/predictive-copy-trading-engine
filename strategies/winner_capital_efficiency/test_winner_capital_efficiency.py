"""Synthetic tests for winner_capital_efficiency. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_capital_efficiency.capital import analyze

H = 3_600_000
START = 1773525600000


def frame(rows):
    base = {"side": "long", "gross_pnl": 0.0, "fees_usd": 0.0,
            "entry_px": 100.0, "exit_px": 100.0, "qty": 10.0,
            "entry_t": START, "exit_t": START + 24 * H, "net_pnl": 0.0}
    return pd.DataFrame([{**base, **r} for r in rows])


class TestCapital(unittest.TestCase):
    def test_efficient_book_passes(self):
        # 10 trades, $1k entry notional each, +$20 net each.
        a = analyze(frame([{"net_pnl": 20.0, "gross_pnl": 20.9,
                            "fees_usd": 0.9}] * 10),
                    fee_rate_per_side=0.00045)
        self.assertTrue(a["gate"]["passes"])
        self.assertAlmostEqual(a["traded_notional_usd"], 20_000.0)
        self.assertAlmostEqual(a["net_bp_per_traded_notional"], 100.0)
        self.assertAlmostEqual(a["turnover_x_book_capital"], 20_000 / 60_000)
        self.assertAlmostEqual(a["fees_implied_traded_notional_usd"], 20_000.0)
        self.assertAlmostEqual(a["net_usd_per_position_day_deployed"], 20.0)

    def test_thin_edge_fails_bp_leg(self):
        a = analyze(frame([{"net_pnl": 0.5}] * 10))  # 2.5bp traded
        self.assertFalse(a["gate"]["passes"])
        self.assertLess(a["net_bp_per_traded_notional"], 15.0)

    def test_churn_fails_turnover_leg(self):
        # Huge qty, fat bp, but turnover >> 100x the $60k book.
        a = analyze(frame([{"net_pnl": 50_000.0, "qty": 10_000.0}] * 10))
        self.assertGreater(a["net_bp_per_traded_notional"], 15.0)
        self.assertGreater(a["turnover_x_book_capital"], 100.0)
        self.assertFalse(a["gate"]["passes"])

    def test_empty_fails_closed(self):
        a = analyze(frame([]))
        self.assertEqual(a["trades"], 0)
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])

    def test_concurrency_overlap(self):
        rows = [{"net_pnl": 10.0, "entry_t": START, "exit_t": START + 10 * H},
                {"net_pnl": 10.0, "entry_t": START + 5 * H,
                 "exit_t": START + 15 * H}]
        a = analyze(frame(rows), start_ms=START, end_ms=START + 20 * H)
        self.assertEqual(a["max_concurrent_positions"], 2)
        self.assertAlmostEqual(a["max_concurrent_notional_usd"], 2_000.0)
        self.assertAlmostEqual(a["deployed_union_hours"], 15.0)
        # area = 1000*5 + 2000*5 + 1000*5 = 20000 notional-h / 20h
        self.assertAlmostEqual(a["mean_concurrent_notional_usd"], 1_000.0)
        self.assertAlmostEqual(a["sum_hold_hours"], 20.0)

    def test_by_underlying(self):
        df = frame([{"net_pnl": 20.0}, {"net_pnl": -5.0}])
        df["underlying"] = ["day_of_week_effect", "hammer"]
        a = analyze(df)
        self.assertAlmostEqual(
            a["by_underlying"]["hammer"]["net_bp_per_traded_notional"], -25.0)


if __name__ == "__main__":
    unittest.main()
