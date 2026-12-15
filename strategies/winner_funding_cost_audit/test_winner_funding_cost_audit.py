"""Unit tests for winner_funding_cost_audit (synthetic, no network)."""
import unittest

import pandas as pd

from strategies.winner_funding_cost_audit.funding_audit import (
    analyze, audit_trades)

H = 3_600_000


def _funding(rates, start=0):
    return {"BTC": pd.DataFrame(
        {"t": [start + i * H for i in range(len(rates))],
         "funding_rate": rates})}


def _trade(side="long", entry=0, exit_=3 * H, net=100.0, gross=110.0):
    return pd.DataFrame([{
        "underlying": "hammer", "coin": "BTC", "side": side,
        "entry_t": entry, "exit_t": exit_, "exit_reason": "signal",
        "entry_px": 100.0, "qty": 100.0,  # notional $10k
        "net_pnl": net, "gross_pnl": gross, "fees_usd": 10.0}])


class TestFundingAudit(unittest.TestCase):
    def test_long_pays_positive_funding(self):
        tr = audit_trades(_trade("long"), _funding([0.0001] * 3))
        self.assertAlmostEqual(tr["funding_usd"].iloc[0], -3.0)  # 3bp of 10k
        self.assertAlmostEqual(tr["funding_bp"].iloc[0], -3.0)
        self.assertTrue(tr["full_coverage"].iloc[0])

    def test_short_receives_positive_funding(self):
        tr = audit_trades(_trade("short"), _funding([0.0001] * 3))
        self.assertAlmostEqual(tr["funding_usd"].iloc[0], 3.0)

    def test_window_excludes_exit_bar(self):
        # Rate spike AT exit_t must not be charged.
        tr = audit_trades(_trade("long"), _funding([0.0, 0.0, 0.0, 0.01]))
        self.assertAlmostEqual(tr["funding_usd"].iloc[0], 0.0)

    def test_partial_coverage_flagged(self):
        a = analyze(_trade("long"), _funding([0.0001]))  # 1 of 3 bars
        self.assertEqual(a["coverage"]["full_coverage_trades"], 0)
        self.assertEqual(a["coverage"]["bars_expected"], 3)

    def test_gate_passes_small_funding(self):
        a = analyze(_trade("long"), _funding([0.00001] * 3))
        self.assertTrue(a["gate"]["passes"])  # -$0.30, -0.3bp/trade

    def test_gate_fails_large_funding(self):
        a = analyze(_trade("long"), _funding([0.001] * 3))
        self.assertFalse(a["gate"]["passes"])  # -$30 = 27% of gross

    def test_empty_fails_closed(self):
        self.assertFalse(analyze(_trade().iloc[0:0], _funding([]))
                         ["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
