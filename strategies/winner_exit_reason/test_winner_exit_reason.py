"""Unit tests for winner_exit_reason (synthetic only, no network)."""
import unittest

import pandas as pd

from strategies.winner_exit_reason.exit_reason import analyze


def _trades(rows):
    out = []
    for reason, net, slug in rows:
        out.append({"underlying": slug, "coin": "BTC", "side": "long",
                    "entry_t": 0, "exit_t": 3_600_000, "exit_reason": reason,
                    "net_pnl": float(net), "gross_pnl": float(net) + 1.0,
                    "fees_usd": 1.0})
    return pd.DataFrame(out)


class TestExitReason(unittest.TestCase):
    def test_partition_sums(self):
        a = analyze(_trades([("signal", 10, "hammer"), ("stop", -5, "hammer"),
                             ("target", 20, "day_of_week_effect")]))
        self.assertEqual(sum(m["trades"] for m in a["reasons"].values()), 3)
        self.assertAlmostEqual(
            sum(m["net_pnl_usd"] for m in a["reasons"].values()), 25.0)

    def test_gate_passes_spread(self):
        rows = ([("signal", 10, "hammer")] * 25
                + [("target", 10, "day_of_week_effect")] * 25
                + [("stop", -2, "hammer")] * 25)
        self.assertTrue(analyze(_trades(rows))["gate"]["passes"])

    def test_gate_fails_single_reason(self):
        rows = [("signal", 10, "hammer")] * 30 + [("stop", -1, "hammer")] * 30
        self.assertFalse(analyze(_trades(rows))["gate"]["passes"])

    def test_empty_fails_closed(self):
        self.assertFalse(analyze(_trades([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
