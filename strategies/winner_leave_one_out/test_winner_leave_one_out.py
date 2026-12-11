"""Unit tests for winner_leave_one_out. Synthetic only: no network,
no data/ cache.

Run from repo root:
    python3 -m unittest discover -s strategies/winner_leave_one_out -t .
"""

import unittest

import pandas as pd

from strategies.winner_leave_one_out import concentration as conc


def _trades():
    # entry_t ms: 2026-03-16 is a Monday, 2026-03-17 Tuesday,
    # 2026-04-01 Wednesday (UTC midnights).
    rows = [
        # coin, entry_t, net
        ("BTC", 1773619200000, 100.0),   # Mon 2026-03-16
        ("BTC", 1773705600000, -40.0),   # Tue 2026-03-17
        ("ETH", 1773619200000, 60.0),    # Mon
        ("ETH", 1775001600000, 30.0),    # Wed 2026-04-01
        ("HYPE", 1775001600000, -10.0),  # Wed
    ]
    return pd.DataFrame({
        "coin": [r[0] for r in rows],
        "entry_t": [r[1] for r in rows],
        "net_pnl": [r[2] for r in rows],
        "gross_pnl": [r[2] + 5.0 for r in rows],
        "fees_usd": [5.0] * len(rows),
    })


class TestAnnotate(unittest.TestCase):
    def test_weekday_and_month_utc(self):
        out = conc.annotate_trades(_trades())
        self.assertEqual(out["entry_weekday"].tolist(),
                         ["Mon", "Tue", "Mon", "Wed", "Wed"])
        self.assertEqual(out["entry_month"].tolist(),
                         ["2026-03", "2026-03", "2026-03",
                          "2026-04", "2026-04"])


class TestContribution(unittest.TestCase):
    def test_by_coin_shares_sum_to_one(self):
        t = conc.annotate_trades(_trades())
        table = conc.contribution_table(t, "coin", order=conc.COINS)
        self.assertAlmostEqual(table["BTC"]["net_pnl_usd"], 60.0)
        self.assertAlmostEqual(table["ETH"]["net_pnl_usd"], 90.0)
        self.assertAlmostEqual(table["HYPE"]["net_pnl_usd"], -10.0)
        self.assertAlmostEqual(
            sum(m["share_of_net"] for m in table.values()), 1.0)
        self.assertAlmostEqual(table["ETH"]["share_of_net"], 90.0 / 140.0)

    def test_empty_group_reported_zero(self):
        t = conc.annotate_trades(_trades())
        table = conc.contribution_table(t, "entry_weekday",
                                        order=conc.WEEKDAYS)
        self.assertEqual(table["Sun"]["trades"], 0)
        self.assertEqual(table["Sun"]["net_pnl_usd"], 0.0)


class TestLeaveOneOut(unittest.TestCase):
    def test_kept_plus_removed_equals_total(self):
        t = conc.annotate_trades(_trades())
        loo = conc.leave_one_out(t, "coin", order=conc.COINS)
        for group, row in loo.items():
            self.assertAlmostEqual(
                row["kept"]["net_pnl_usd"] + row["removed_net_usd"], 140.0)
            self.assertEqual(
                row["kept"]["trades"] + row["removed_trades"], 5)
        self.assertAlmostEqual(loo["ETH"]["kept"]["net_pnl_usd"], 50.0)

    def test_weekday_exclusion(self):
        t = conc.annotate_trades(_trades())
        loo = conc.leave_one_out(t, "entry_weekday", order=conc.WEEKDAYS)
        # Monday carried +160 of +140: removing it flips net negative.
        self.assertAlmostEqual(loo["Mon"]["kept"]["net_pnl_usd"], -20.0)


class TestTopK(unittest.TestCase):
    def test_top_k_share(self):
        t = conc.annotate_trades(_trades())
        top = conc.top_k_share(t, ks=(1, 2, 10))
        self.assertAlmostEqual(top["1"]["share_of_net"], 100.0 / 140.0)
        self.assertAlmostEqual(top["2"]["top_k_net_usd"], 160.0)
        # k > n takes all trades: share is exactly 1.
        self.assertAlmostEqual(top["10"]["share_of_net"], 1.0)


class TestGate(unittest.TestCase):
    def _loo(self, kept_nets):
        return {"coin": {g: {"kept": {"net_pnl_usd": v}}
                         for g, v in kept_nets.items()}}

    def test_pass_requires_both(self):
        self.assertTrue(conc.evaluate_gate(
            self._loo({"BTC": 10.0, "ETH": 5.0}), 0.30)["passes"])
        self.assertFalse(conc.evaluate_gate(
            self._loo({"BTC": 10.0, "ETH": -1.0}), 0.30)["passes"])
        self.assertFalse(conc.evaluate_gate(
            self._loo({"BTC": 10.0, "ETH": 5.0}), 0.50)["passes"])
        self.assertFalse(conc.evaluate_gate(
            self._loo({"BTC": 10.0, "ETH": 5.0}), 0.80)["passes"])

    def test_zero_kept_net_counts_as_flip(self):
        gate = conc.evaluate_gate(self._loo({"BTC": 0.0}), 0.10)
        self.assertFalse(gate["passes"])
        self.assertEqual(gate["flipping_exclusions"], ["coin=BTC"])

    def test_worst_exclusion_named(self):
        gate = conc.evaluate_gate(
            self._loo({"BTC": 50.0, "ETH": 5.0, "HYPE": 90.0}), 0.10)
        self.assertEqual(gate["worst_exclusion_by_key"]["coin"]["group"],
                         "ETH")


class TestTradeMetrics(unittest.TestCase):
    def test_metrics_and_pf(self):
        m = conc.trade_metrics(_trades())
        self.assertEqual(m["trades"], 5)
        self.assertAlmostEqual(m["net_pnl_usd"], 140.0)
        self.assertAlmostEqual(m["profit_factor"], 190.0 / 50.0)
        self.assertAlmostEqual(m["win_rate"], 0.6)
        self.assertAlmostEqual(m["expectancy_usd"], 28.0)

    def test_empty(self):
        m = conc.trade_metrics(_trades().iloc[0:0])
        self.assertEqual(m["trades"], 0)
        self.assertEqual(m["net_pnl_usd"], 0.0)


if __name__ == "__main__":
    unittest.main()
