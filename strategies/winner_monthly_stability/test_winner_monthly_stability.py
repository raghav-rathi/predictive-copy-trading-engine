"""Unit tests for winner_monthly_stability (synthetic, no network)."""
import unittest
from datetime import datetime, timezone

import pandas as pd

from strategies.winner_monthly_stability.monthly_stability import (
    analyze, month_key, monthly_breakdown)


def _ms(year, month, day=15, hour=12):
    return int(datetime(year, month, day, hour,
                        tzinfo=timezone.utc).timestamp() * 1000)


def _trades(rows):
    """rows: list of (exit_t_ms, net_pnl). Gross = net + 10 fee."""
    return pd.DataFrame([{
        "underlying": "hammer", "coin": "BTC", "side": "long",
        "entry_t": t - 3_600_000, "exit_t": t, "exit_reason": "signal",
        "net_pnl": net, "gross_pnl": net + 10.0, "fees_usd": 10.0,
    } for t, net in rows])


def _month(year, month, nets):
    return [(_ms(year, month, day=1 + i % 27), net)
            for i, net in enumerate(nets)]


class TestMonthlyStability(unittest.TestCase):
    def test_month_key_utc_boundary(self):
        self.assertEqual(month_key(_ms(2026, 12, 31, 23)), "2026-12")
        self.assertEqual(month_key(_ms(2027, 1, 1, 0)), "2027-01")

    def test_partition_metrics_and_share(self):
        rows = (_month(2026, 4, [100.0] * 10)
                + _month(2026, 5, [-50.0, 150.0] * 5))
        a = analyze(_trades(rows))
        apr, may = a["by_month"]["2026-04"], a["by_month"]["2026-05"]
        self.assertEqual(apr["trades"], 10)
        self.assertAlmostEqual(apr["net_pnl_usd"], 1000.0)
        self.assertAlmostEqual(apr["gross_pnl_usd"], 1100.0)
        self.assertAlmostEqual(apr["total_fees_usd"], 100.0)
        self.assertAlmostEqual(apr["win_rate"], 1.0)
        self.assertAlmostEqual(apr["expectancy_usd"], 100.0)
        self.assertAlmostEqual(may["net_pnl_usd"], 500.0)
        self.assertAlmostEqual(may["win_rate"], 0.5)
        self.assertAlmostEqual(may["profit_factor"], 3.0)  # 750/250
        self.assertAlmostEqual(apr["share_of_total_net"], 1000.0 / 1500.0)
        self.assertAlmostEqual(a["partition_net_check_usd"], 0.0)
        self.assertEqual(a["best_month"], "2026-04")
        self.assertEqual(a["worst_month"], "2026-05")

    def test_gate_passes_broad_and_unconcentrated(self):
        rows = []
        for m in (4, 5, 6, 7):  # 4 qualifying months, all +$1000
            rows += _month(2026, m, [100.0] * 10)
        a = analyze(_trades(rows))
        self.assertTrue(a["gate"]["passes"])  # 100% pos, max share 25%
        self.assertAlmostEqual(a["gate"]["frac_positive_qualifying"], 1.0)
        self.assertAlmostEqual(
            a["gate"]["max_month_share_of_total_net"], 0.25)

    def test_gate_fails_concentration(self):
        rows = _month(2026, 4, [1000.0] * 10)  # +$10k of $10.3k total
        for m in (5, 6, 7):
            rows += _month(2026, m, [10.0] * 10)
        a = analyze(_trades(rows))
        self.assertFalse(a["gate"]["passes"])  # share leg fails alone
        self.assertAlmostEqual(a["gate"]["frac_positive_qualifying"], 1.0)
        self.assertGreater(a["gate"]["max_month_share_of_total_net"], 0.5)

    def test_gate_fails_too_few_positive_months(self):
        rows = (_month(2026, 4, [100.0] * 10)
                + _month(2026, 5, [-10.0] * 10)
                + _month(2026, 6, [-10.0] * 10)
                + _month(2026, 7, [100.0] * 10))
        a = analyze(_trades(rows))
        self.assertFalse(a["gate"]["passes"])  # 2/4 = 50% < 70%
        self.assertAlmostEqual(a["gate"]["frac_positive_qualifying"], 0.5)

    def test_thin_month_excluded_from_fraction_but_not_share(self):
        rows = []
        for m in (4, 5, 6, 7):
            rows += _month(2026, m, [100.0] * 10)  # +$1000 each
        rows += _month(2026, 8, [-500.0] * 3)  # thin losing month
        a = analyze(_trades(rows))
        self.assertEqual(a["gate"]["qualifying_months"], 4)
        self.assertAlmostEqual(a["gate"]["frac_positive_qualifying"], 1.0)
        self.assertFalse(a["by_month"]["2026-08"]["qualifies"])
        # Share leg still sees every month: 1000/2500 = 40% passes.
        self.assertTrue(a["gate"]["passes"])

    def test_negative_total_fails_closed(self):
        rows = (_month(2026, 4, [100.0] * 10)
                + _month(2026, 5, [-200.0] * 10))
        a = analyze(_trades(rows))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "pooled net <= 0")

    def test_empty_fails_closed(self):
        empty = _trades([(_ms(2026, 4), 1.0)]).iloc[0:0]
        a = analyze(empty)
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(monthly_breakdown(empty), {})


if __name__ == "__main__":
    unittest.main()
