"""Synthetic tests for winner_weekend_pnl_share. No cache/network."""

import unittest
from datetime import datetime, timedelta, timezone

import pandas as pd

from strategies.winner_weekend_pnl_share.weekend import analyze

MON = datetime(2026, 3, 16, 12, tzinfo=timezone.utc)  # a Monday


def frame(rows):
    base = {"side": "long", "gross_pnl": 0.0, "fees_usd": 0.0,
            "underlying": "hammer", "coin": "BTC", "net_pnl": 0.0}
    out = []
    for r in rows:
        d = {**base, **r}
        day = d.pop("day_offset", 0)
        d["exit_t"] = int((MON + timedelta(days=day)).timestamp() * 1000)
        d["entry_t"] = d["exit_t"] - 3_600_000
        out.append(d)
    return pd.DataFrame(out)


class TestWeekend(unittest.TestCase):
    def test_healthy_weekend_passes(self):
        # 8 weekday (Mon-Fri offsets 0-4) + 2 weekend (Sat=5, Sun=6).
        rows = [{"day_offset": i % 5, "net_pnl": 10.0} for i in range(8)]
        rows += [{"day_offset": 5, "net_pnl": 30.0},
                 {"day_offset": 6, "net_pnl": -10.0}]
        a = analyze(frame(rows))
        self.assertEqual(a["weekend"]["trades"], 2)
        self.assertAlmostEqual(a["weekend"]["trade_share"], 0.2)
        self.assertAlmostEqual(a["weekend"]["expectancy_usd"], 10.0)
        self.assertAlmostEqual(a["weekend"]["net_share"], 20.0 / 100.0)
        self.assertTrue(a["gate"]["passes"])

    def test_negative_weekend_expectancy_fails(self):
        rows = [{"day_offset": i % 5, "net_pnl": 10.0} for i in range(8)]
        rows += [{"day_offset": 5, "net_pnl": -30.0},
                 {"day_offset": 6, "net_pnl": -10.0}]
        a = analyze(frame(rows))
        self.assertLess(a["weekend"]["expectancy_usd"], 0)
        self.assertFalse(a["gate"]["passes"])

    def test_tiny_weekend_share_fails_band(self):
        rows = [{"day_offset": i % 5, "net_pnl": 10.0} for i in range(19)]
        rows += [{"day_offset": 5, "net_pnl": 50.0}]
        a = analyze(frame(rows))
        self.assertAlmostEqual(a["weekend"]["trade_share"], 0.05)
        self.assertFalse(a["gate"]["passes"])

    def test_weekday_table_and_mechanical_dow(self):
        rows = [{"day_offset": 1, "net_pnl": 10.0,
                 "underlying": "day_of_week_effect"},
                {"day_offset": 5, "net_pnl": 10.0}]
        a = analyze(frame(rows))
        self.assertEqual(a["by_weekday"]["Tue"]["trades"], 1)
        self.assertEqual(a["by_weekday"]["Sat"]["trades"], 1)
        self.assertEqual(
            a["by_underlying"]["day_of_week_effect"]["weekend"]["trades"], 0)
        self.assertEqual(a["by_underlying"]["hammer"]["weekend"]["trades"], 1)

    def test_empty_fails_closed(self):
        a = analyze(frame([]))
        self.assertEqual(a["trades"], 0)
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])


if __name__ == "__main__":
    unittest.main()
