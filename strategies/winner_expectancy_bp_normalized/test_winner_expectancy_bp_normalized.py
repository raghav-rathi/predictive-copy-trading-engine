"""Synthetic tests for winner_expectancy_bp_normalized. No cache, no network."""
import unittest
import pandas as pd
from strategies.winner_expectancy_bp_normalized import bp_normalized as C
from strategies.winner_expectancy_bp_normalized import risk as R

def frame(rows):
    return pd.DataFrame(rows, columns=["underlying","coin","side","entry_t",
        "exit_t","exit_reason","net_pnl","gross_pnl","fees_usd","qty",
        "entry_px","exit_px"])
def row(coin="BTC", slug="hammer", net=20.0, gross=29.0, fees=9.0):
    return [slug, coin, "long", 0, 3600000, "signal", net, gross, fees, 0.1, 100000.0, 100100.0]

class TestBp(unittest.TestCase):
    def test_bp_math(self):
        df = C.trade_bp(frame([row()]))
        self.assertAlmostEqual(df["notional_usd"].iloc[0], 10000.0)
        self.assertAlmostEqual(df["net_pnl_bp"].iloc[0], 20.0)
        self.assertAlmostEqual(df["fees_usd_bp"].iloc[0], 9.0)
    def test_gate_pass(self):
        rows = [row(c) for c in R.COINS for _ in range(3)]
        a = C.analyze(frame(rows))
        self.assertTrue(a["gate"]["passes"]); self.assertEqual(a["trades"], 9)
    def test_gate_fail_low_bp(self):
        rows = [row(c, net=5.0) for c in R.COINS]
        self.assertFalse(C.analyze(frame(rows))["gate"]["passes"])
    def test_gate_fail_negative_coin(self):
        rows = [row("BTC", net=100.0), row("ETH", net=100.0), row("HYPE", net=-1.0)]
        a = C.analyze(frame(rows))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["failing_coins"], ["HYPE"])
    def test_median(self):
        rows = [row(net=10.0), row(net=20.0), row(net=90.0)]
        self.assertAlmostEqual(C.analyze(frame(rows))["pooled"]["net_bp_median"], 20.0)
    def test_empty(self):
        a = C.analyze(frame([]))
        self.assertEqual(a["trades"], 0); self.assertFalse(a["gate"]["passes"])
    def test_window(self):
        self.assertEqual(R.END_MS - R.START_MS, 6976 * 3600000)
    def test_summary_lines(self):
        rows = [row(c) for c in R.COINS]
        self.assertEqual(len(C.summary_lines(C.analyze(frame(rows)))), 6)
if __name__ == "__main__":
    unittest.main()
