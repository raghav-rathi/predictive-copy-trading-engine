"""Synthetic tests for winner_exit_weekday_profile. No cache, no network."""
import unittest
import pandas as pd
from strategies.winner_exit_weekday_profile import exit_weekday as C
from strategies.winner_exit_weekday_profile import risk as R
# 2026-12-28 is a Monday; exit_t offsets in days from its 00:00 UTC.
MON = 1798416000000
def frame(specs):
    rows = []
    for day_off, net in specs:
        rows.append(["hammer","BTC","long",0,MON+day_off*86400000,"signal",
                     net,net+9.0,9.0,0.1,100000.0,100100.0])
    return pd.DataFrame(rows, columns=["underlying","coin","side","entry_t",
        "exit_t","exit_reason","net_pnl","gross_pnl","fees_usd","qty",
        "entry_px","exit_px"])
class TestExitWeekday(unittest.TestCase):
    def test_monday_bucket(self):
        a = C.analyze(frame([(0, 50.0)] * 12))
        self.assertEqual(a["weekdays"]["Mon"]["trades"], 12)
        self.assertAlmostEqual(a["weekdays"]["Mon"]["net_pnl_usd"], 600.0)
    def test_concentration_fails(self):
        a = C.analyze(frame([(3, 100.0)] * 12 + [(0, 1.0)] * 12))
        self.assertFalse(a["gate"]["passes"])
        self.assertGreater(a["gate"]["max_weekday_share"], 0.4)
    def test_spread_passes(self):
        specs = [(d, 10.0) for d in range(7) for _ in range(12)]
        self.assertTrue(C.analyze(frame(specs))["gate"]["passes"])
    def test_few_positive_fails(self):
        specs = [(0, 10.0)] * 12 + [(1, -1.0)] * 12 + [(2, -1.0)] * 12 + [(3, 10.0)] * 12
        self.assertFalse(C.analyze(frame(specs))["gate"]["passes"])
    def test_empty(self):
        a = C.analyze(frame([]))
        self.assertEqual(a["trades"], 0); self.assertFalse(a["gate"]["passes"])
    def test_window(self):
        self.assertEqual(R.END_MS, 1798639200000)
    def test_summary(self):
        self.assertEqual(len(C.summary_lines(C.analyze(frame([(0, 5.0)])))), 8)
if __name__ == "__main__":
    unittest.main()
