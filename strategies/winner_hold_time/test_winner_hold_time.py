"""Unit tests for winner_hold_time (synthetic only, no network)."""
import unittest

import pandas as pd

from strategies.winner_hold_time.hold_time import analyze, bucket_of


def _trades(rows):
    base = {"underlying": "day_of_week_effect", "coin": "BTC",
            "side": "long", "gross_pnl": 0.0, "fees_usd": 1.0,
            "exit_reason": "signal"}
    out = []
    for hold_h, net, slug in rows:
        r = dict(base, underlying=slug, entry_t=0,
                 exit_t=int(hold_h * 3_600_000), net_pnl=float(net),
                 gross_pnl=float(net) + 1.0)
        out.append(r)
    return pd.DataFrame(out)


class TestHoldTime(unittest.TestCase):
    def test_bucket_edges(self):
        self.assertEqual(bucket_of(0.5), "<=4h")
        self.assertEqual(bucket_of(4.0), "<=4h")
        self.assertEqual(bucket_of(12.0), "5-12h")
        self.assertEqual(bucket_of(100.0), ">72h")

    def test_partition_sums(self):
        rows = [(2, 10, "hammer"), (8, -5, "hammer"), (20, 30, "day_of_week_effect"),
                (50, 5, "day_of_week_effect"), (100, -2, "hammer")]
        a = analyze(_trades(rows))
        self.assertEqual(sum(m["trades"] for m in a["buckets"].values()), 5)
        self.assertAlmostEqual(
            sum(m["net_pnl_usd"] for m in a["buckets"].values()), 38.0)

    def test_gate_fails_fast_book(self):
        rows = [(1, 10, "hammer")] * 30
        a = analyze(_trades(rows))
        self.assertFalse(a["gate"]["passes"])

    def test_gate_passes_spread_book(self):
        rows = ([(8, 10, "hammer")] * 25 + [(20, 10, "day_of_week_effect")] * 25
                + [(50, 10, "day_of_week_effect")] * 25)
        a = analyze(_trades(rows))
        self.assertTrue(a["gate"]["passes"])

    def test_empty_fails_closed(self):
        a = analyze(_trades([]))
        self.assertFalse(a["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
