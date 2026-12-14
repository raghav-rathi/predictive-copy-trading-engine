"""Unit tests for winner_entry_hour (synthetic only, no network)."""
import unittest

import pandas as pd

from strategies.winner_entry_hour.entry_hour import analyze, block_of


def _trades(rows):
    out = []
    for hour, net in rows:
        out.append({"underlying": "hammer", "coin": "BTC", "side": "long",
                    "entry_t": int(hour * 3_600_000), "exit_t": int((hour + 2) * 3_600_000),
                    "exit_reason": "signal", "net_pnl": float(net),
                    "gross_pnl": float(net) + 1.0, "fees_usd": 1.0})
    return pd.DataFrame(out)


class TestEntryHour(unittest.TestCase):
    def test_block_edges(self):
        self.assertEqual(block_of(0), "00-05Z")
        self.assertEqual(block_of(5), "00-05Z")
        self.assertEqual(block_of(6), "06-11Z")
        self.assertEqual(block_of(23), "18-23Z")
        with self.assertRaises(ValueError):
            block_of(24)

    def test_partition_sums(self):
        a = analyze(_trades([(1, 10), (7, -5), (13, 20), (19, 3)]))
        self.assertEqual(sum(m["trades"] for m in a["blocks"].values()), 4)
        self.assertAlmostEqual(
            sum(m["net_pnl_usd"] for m in a["blocks"].values()), 28.0)

    def test_gate_passes_broad(self):
        rows = [(1, 10)] * 35 + [(7, 10)] * 35 + [(13, 10)] * 35 + [(19, -1)] * 35
        self.assertTrue(analyze(_trades(rows))["gate"]["passes"])

    def test_gate_fails_concentrated(self):
        rows = [(1, 100)] * 35 + [(7, 1)] * 35 + [(13, 1)] * 35
        self.assertFalse(analyze(_trades(rows))["gate"]["passes"])

    def test_empty_fails_closed(self):
        self.assertFalse(analyze(_trades([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
