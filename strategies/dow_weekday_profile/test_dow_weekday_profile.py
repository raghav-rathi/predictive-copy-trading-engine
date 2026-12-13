"""Unit tests for dow_weekday_profile. Synthetic only: no network,
no data/ cache.

Run from repo root:
    python3 -m unittest strategies.dow_weekday_profile.test_dow_weekday_profile
"""

import datetime
import unittest

import pandas as pd

from strategies.dow_weekday_profile import risk as cfg
from strategies.dow_weekday_profile import weekday_profile as wp

# 2026-03-16 is a Monday (window opens Sat 2026-03-14 22:00 UTC).
MONDAY = datetime.datetime(2026, 3, 16, tzinfo=datetime.timezone.utc)


def entry_ms(weekday_offset, hour=0):
    ts = MONDAY + datetime.timedelta(days=weekday_offset, hours=hour)
    return int(ts.timestamp() * 1000)


def trades(rows):
    """rows: (weekday_offset Mon=0, net[, count]) -> trade frame."""
    out = []
    for row in rows:
        offset, net = row[:2]
        count = row[2] if len(row) > 2 else 1
        out.extend([{
            "entry_t": entry_ms(offset), "net_pnl": float(net),
            "gross_pnl": float(net) + 1.0, "fees_usd": 1.0,
        }] * count)
    return pd.DataFrame(out)


# Mon +30, Thu +60: ex-Thu positive but only 2 weekdays positive.
TWO_LEG = trades([(0, 10.0, 3), (3, 20.0, 3)])
# Thu carries it: Mon -10, Thu +60.
THU_CARRIES = trades([(0, -10.0), (3, 60.0)])
# Broad: Mon/Tue/Wed/Thu all positive.
BROAD = trades([(0, 10.0), (1, 10.0), (2, 10.0), (3, 10.0)])


class TestWeekdayBucketing(unittest.TestCase):
    def test_entry_weekday_utc(self):
        frame = trades([(0, 1.0), (3, 1.0), (6, 1.0)])
        self.assertEqual(list(wp.entry_weekday(frame)), [0, 3, 6])

    def test_late_sunday_utc_stays_sunday(self):
        frame = pd.DataFrame([{
            "entry_t": entry_ms(6, hour=23), "net_pnl": 1.0,
            "gross_pnl": 2.0, "fees_usd": 1.0}])
        self.assertEqual(int(wp.entry_weekday(frame).iloc[0]), 6)

    def test_per_weekday_all_seven_keys(self):
        profile = wp.per_weekday(TWO_LEG)
        self.assertEqual(list(profile), list(wp.WEEKDAY_NAMES))
        self.assertAlmostEqual(profile["Mon"]["net_pnl_usd"], 30.0)
        self.assertAlmostEqual(profile["Thu"]["net_pnl_usd"], 60.0)
        self.assertEqual(profile["Tue"]["trades"], 0)
        self.assertFalse(profile["Tue"]["net_positive"])

    def test_partition_exact(self):
        check = wp.partition_check(TWO_LEG)
        self.assertTrue(check["partitions_exactly"])
        self.assertEqual(check["slice_trades_sum"], 6)
        self.assertAlmostEqual(check["pooled_net_usd"], 90.0)

    def test_ex_thursday_and_thursday_only_complement(self):
        ex = wp.ex_thursday(TWO_LEG)
        thu = wp.thursday_only(TWO_LEG)
        self.assertAlmostEqual(ex["net_pnl_usd"], 30.0)
        self.assertAlmostEqual(thu["net_pnl_usd"], 60.0)
        self.assertEqual(ex["trades"] + thu["trades"], 6)

    def test_thursday_share(self):
        self.assertAlmostEqual(wp.thursday_share(TWO_LEG), 60.0 / 90.0)
        # Opposite-sign ex-Thu: share exceeds 1 (concentration).
        self.assertAlmostEqual(wp.thursday_share(THU_CARRIES), 60.0 / 50.0)
        self.assertIsNone(wp.thursday_share(trades([(0, 0.0)])))

    def test_missing_entry_t_raises(self):
        bad = pd.DataFrame({"net_pnl": [1.0], "gross_pnl": [1.0],
                            "fees_usd": [0.0]})
        with self.assertRaises(ValueError):
            wp.per_weekday(bad)


class TestGate(unittest.TestCase):
    def _gate(self, frame):
        return wp.evaluate_gate(wp.per_weekday(frame), wp.ex_thursday(frame))

    def test_broad_book_passes(self):
        gate = self._gate(BROAD)
        self.assertTrue(gate["ex_thursday_positive"])
        self.assertEqual(gate["weekdays_positive_count"], 4)
        self.assertTrue(gate["passes"])

    def test_two_leg_book_fails_breadth(self):
        gate = self._gate(TWO_LEG)
        self.assertTrue(gate["ex_thursday_positive"])
        self.assertEqual(gate["weekdays_positive_count"], 2)
        self.assertFalse(gate["passes"])

    def test_thursday_carries_fails_both(self):
        gate = self._gate(THU_CARRIES)
        self.assertFalse(gate["ex_thursday_positive"])
        self.assertFalse(gate["passes"])

    def test_empty_fails_closed(self):
        gate = wp.evaluate_gate({}, {})
        self.assertFalse(gate["passes"])


class TestRiskConstants(unittest.TestCase):
    def test_window_and_costs(self):
        self.assertEqual(cfg.START_MS, 1773525600000)
        self.assertEqual(cfg.END_MS, 1797170400000)
        for haircut, taker in ((cfg.RISK_DOWE_HAIRCUT, cfg.RISK_DOWE_TAKER),
                               (cfg.RISK_HAMMER_HAIRCUT, cfg.RISK_HAMMER_TAKER)):
            self.assertAlmostEqual(
                2 * (haircut.fee_rate + haircut.slippage_rate), 0.0009)
            self.assertAlmostEqual(
                2 * (taker.fee_rate + taker.slippage_rate), 0.0011)


if __name__ == "__main__":
    unittest.main()
