"""Synthetic tests for winner_fee_drag_by_coin. No cache, no network."""
import unittest
import pandas as pd
from strategies.winner_fee_drag_by_coin import fee_drag as C
from strategies.winner_fee_drag_by_coin import risk as R
def frame(rows):
    return pd.DataFrame(rows, columns=["underlying","coin","side","entry_t",
        "exit_t","exit_reason","net_pnl","gross_pnl","fees_usd","qty",
        "entry_px","exit_px"])
def row(coin="BTC", net=91.0, gross=100.0, fees=9.0):
    return ["hammer", coin, "long", 0, 3600000, "signal", net, gross, fees,
            0.1, 100000.0, 100100.0]
class TestFeeDrag(unittest.TestCase):
    def test_share_math(self):
        b = C.bucket(frame([row(), row(net=-59.0, gross=-50.0)]))
        self.assertAlmostEqual(b["fee_share_gross_wins"], 0.18)
        self.assertAlmostEqual(b["fees_per_trade_usd"], 9.0)
    def test_gate_pass(self):
        a = C.analyze(frame([row(c) for c in R.COINS]))
        self.assertTrue(a["gate"]["passes"])
    def test_gate_fail_share(self):
        a = C.analyze(frame([row("BTC"), row("ETH"), row("HYPE", net=1.0, gross=10.0)]))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("HYPE", a["gate"]["failing_coins"])
    def test_gate_fail_negative_exp(self):
        a = C.analyze(frame([row("BTC"), row("ETH"), row("HYPE", net=-100.0, gross=-91.0)]))
        self.assertFalse(a["gate"]["passes"])
    def test_empty(self):
        a = C.analyze(frame([]))
        self.assertEqual(a["trades"], 0); self.assertFalse(a["gate"]["passes"])
    def test_window(self):
        self.assertEqual(R.START_MS, 1773525600000)
    def test_summary(self):
        self.assertEqual(len(C.summary_lines(C.analyze(frame([row(c) for c in R.COINS])))), 6)
if __name__ == "__main__":
    unittest.main()
