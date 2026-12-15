"""Unit tests for winner_equity_curve_gate (synthetic, no network)."""
import unittest

import pandas as pd

from strategies.winner_equity_curve_gate.equity_gate import (
    analyze, apply_gate)

H = 3_600_000


def _trades(specs):
    """specs: (entry_h, exit_h, net) tuples."""
    coins = ("BTC", "ETH", "HYPE")
    return pd.DataFrame([
        {"underlying": "hammer", "coin": coins[i % 3], "side": "long",
         "entry_t": int(e * H), "exit_t": int(x * H),
         "exit_reason": "signal", "net_pnl": float(net),
         "gross_pnl": float(net) + 1.0, "fees_usd": 1.0}
        for i, (e, x, net) in enumerate(specs)])


def _closed_block(n, net, start_h=0):
    return [(start_h + i, start_h + i + 1, net) for i in range(n)]


class TestEquityGate(unittest.TestCase):
    def test_inactive_until_min_closed(self):
        # 19 losing closes, then an entry: gate still inactive.
        specs = _closed_block(19, -10) + [(100, 101, 5)]
        _, taken, decisions = apply_gate(_trades(specs))
        self.assertTrue(taken.all())
        self.assertEqual(decisions, 0)

    def test_skips_after_negative_trailing20(self):
        specs = _closed_block(20, -10) + [(100, 101, 5), (102, 103, 5)]
        _, taken, _ = apply_gate(_trades(specs))
        self.assertFalse(taken[-1])
        self.assertFalse(taken[-2])

    def test_takes_after_positive_trailing20(self):
        specs = _closed_block(20, 10) + [(100, 101, 5)]
        _, taken, _ = apply_gate(_trades(specs))
        self.assertTrue(taken.all())

    def test_causal_open_trade_not_in_trailing(self):
        # 20 winners closed; a huge loser still OPEN at next entry
        # must not affect the decision (no lookahead).
        specs = _closed_block(20, 10) + [(50, 500, -100_000),
                                         (100, 101, 5)]
        _, taken, _ = apply_gate(_trades(specs))
        self.assertTrue(taken[-1])

    def test_shadow_reopens_taken_only_locks_out(self):
        # 20 losers close, then 20 shadow winners close while gated
        # off; shadow gate reopens, taken-only never does.
        specs = (_closed_block(20, -10)
                 + _closed_block(20, 50, start_h=100)
                 + [(300, 301, 5)])
        _, taken_shadow, _ = apply_gate(_trades(specs), shadow=True)
        _, taken_only, _ = apply_gate(_trades(specs), shadow=False)
        self.assertTrue(taken_shadow[-1])
        self.assertFalse(taken_only[-1])

    def test_gate_pass_and_fail_shapes(self):
        # Losers first (gated off later entries are winners):
        # construct ungated net > 0 with gated exp higher.
        specs = (_closed_block(20, -1)
                 + [(100 + i, 101 + i, -50) for i in range(5)]
                 + _closed_block(20, 100, start_h=200)
                 + [(400, 401, 100)])
        a = analyze(_trades(specs))
        self.assertIn("passes", a["gate"])
        self.assertIsNotNone(a["primary_shadow_trailing20"]
                             ["net_retention"])

    def test_empty_fails_closed(self):
        self.assertFalse(analyze(_trades([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
