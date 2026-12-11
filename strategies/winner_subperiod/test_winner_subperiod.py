"""Unit tests for winner_subperiod. Synthetic only: no network, no data/.

Run from repo root:
    python3 -m unittest discover -s strategies/winner_subperiod -t .
"""

import unittest

import pandas as pd

from strategies.winner_subperiod import subperiod as sp

DAY = 86_400_000
START = 1773525600000  # 2026-03-14 22:00 UTC
END = 1796997600000    # 2026-12-11 14:00 UTC excl.


def _trades(rows):
    """rows: list of (exit_t, net_pnl); gross/fees split synthetically."""
    return pd.DataFrame({
        "exit_t": [r[0] for r in rows],
        "net_pnl": [float(r[1]) for r in rows],
        "gross_pnl": [float(r[1]) + 5.0 for r in rows],
        "fees_usd": [5.0] * len(rows),
    })


class TestSummarize(unittest.TestCase):
    def test_basic(self):
        s = sp.summarize_trades(_trades([(0, 30), (1, -10), (2, -10), (3, 10)]))
        self.assertEqual(s["trades"], 4)
        self.assertAlmostEqual(s["net_pnl_usd"], 20.0)
        self.assertAlmostEqual(s["win_rate"], 0.5)
        self.assertAlmostEqual(s["profit_factor"], 2.0)
        self.assertAlmostEqual(s["expectancy_usd"], 5.0)
        self.assertAlmostEqual(s["total_fees_usd"], 20.0)

    def test_empty_and_all_wins(self):
        self.assertEqual(sp.summarize_trades(_trades([]))["trades"], 0)
        self.assertEqual(sp.summarize_trades(_trades([(0, 10)]))["profit_factor"],
                         float("inf"))


class TestSlices(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(sp.slice_edges(0, 100, 2), [0, 50, 100])
        self.assertEqual(sp.slice_edges(0, 90, 3), [0, 30, 60, 90])
        with self.assertRaises(ValueError):
            sp.slice_edges(0, 100, 0)

    def test_split_by_exit_time(self):
        tr = _trades([(10, 100), (49, -20), (50, 30), (99, -5)])
        halves = sp.split_by_edges(tr, [0, 50, 100])
        self.assertEqual([h["trades"] for h in halves], [2, 2])
        self.assertAlmostEqual(halves[0]["net_pnl_usd"], 80.0)
        self.assertAlmostEqual(halves[1]["net_pnl_usd"], 25.0)

    def test_split_conserves_total(self):
        tr = _trades([(START + i * DAY, (-1) ** i * 10) for i in range(200)])
        thirds = sp.split_by_edges(tr, sp.slice_edges(START, END, 3))
        self.assertEqual(sum(t["trades"] for t in thirds), 200)
        self.assertAlmostEqual(sum(t["net_pnl_usd"] for t in thirds),
                               float(tr["net_pnl"].sum()))


class TestMonthly(unittest.TestCase):
    def test_month_labels_cover_window(self):
        labels = [m[0] for m in sp.month_edges(START, END)]
        self.assertEqual(labels[0], "2026-03")
        self.assertEqual(labels[-1], "2026-12")
        self.assertEqual(len(labels), 10)

    def test_monthly_assignment(self):
        apr1 = int(pd.Timestamp("2026-04-01", tz="UTC").timestamp() * 1000)
        tr = _trades([(apr1 - 1, 10), (apr1, 20), (apr1 + DAY, -5)])
        months = {m["month"]: m for m in sp.monthly(tr, START, END)}
        self.assertAlmostEqual(months["2026-03"]["net_pnl_usd"], 10.0)
        self.assertEqual(months["2026-04"]["trades"], 2)
        self.assertAlmostEqual(months["2026-04"]["net_pnl_usd"], 15.0)
        self.assertEqual(months["2026-12"]["trades"], 0)  # empty months kept


class TestRolling(unittest.TestCase):
    def test_trailing_window(self):
        # One +100 trade exiting day 10 after a midnight-aligned start.
        start = (START // DAY) * DAY
        tr = _trades([(start + 10 * DAY, 100)])
        roll = sp.rolling_net(tr, start, start + 100 * DAY, window_days=60)
        by_end = {s["end_ms"]: s["net_pnl_usd"] for s in roll["series"]}
        self.assertAlmostEqual(by_end[start + 10 * DAY], 100.0)   # just landed
        self.assertAlmostEqual(by_end[start + 69 * DAY], 100.0)   # still inside
        self.assertAlmostEqual(by_end[start + 70 * DAY], 0.0)     # aged out (open left)
        self.assertAlmostEqual(roll["summary"]["max_net_usd"], 100.0)
        self.assertAlmostEqual(roll["summary"]["last_net_usd"], 0.0)

    def test_empty_trades(self):
        roll = sp.rolling_net(_trades([]), START, END)
        self.assertTrue(all(s["net_pnl_usd"] == 0.0 for s in roll["series"]))
        self.assertEqual(roll["summary"]["frac_positive"], 0.0)


class TestGate(unittest.TestCase):
    def _halves(self, a, b):
        return [{"net_pnl_usd": a}, {"net_pnl_usd": b}]

    def test_both_positive_each_passes(self):
        gate = sp.evaluate_gate({"dow": self._halves(10, 5),
                                 "hammer": self._halves(1, 2)})
        self.assertTrue(gate["passes"])

    def test_one_negative_half_fails(self):
        gate = sp.evaluate_gate({"dow": self._halves(10, 5),
                                 "hammer": self._halves(1, -2)})
        self.assertFalse(gate["passes"])
        self.assertTrue(gate["per_underlying"]["dow"]["both_positive"])

    def test_zero_is_not_positive(self):
        gate = sp.evaluate_gate({"dow": self._halves(10, 0),
                                 "hammer": self._halves(1, 2)})
        self.assertFalse(gate["passes"])


if __name__ == "__main__":
    unittest.main()
