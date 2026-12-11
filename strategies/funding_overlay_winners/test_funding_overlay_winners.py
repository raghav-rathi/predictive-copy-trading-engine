"""Synthetic tests for funding_overlay_winners. No network/data."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.funding_overlay_winners import overlay as ov
from strategies.funding_overlay_winners import risk as R

H = R.HOUR_MS


def trades(rows):
    base = {"slug": "hammer", "coin": "BTC", "entry_px": 100.0, "qty": 10.0,
            "gross_pnl": 0.0, "fees_usd": 1.0}
    return pd.DataFrame([{**base, **r} for r in rows])


class TestPaidRateAndBucket(unittest.TestCase):
    def test_signs(self):
        self.assertEqual(ov.paid_rate("long", 2e-5), 2e-5)    # long pays
        self.assertEqual(ov.paid_rate("long", -2e-5), -2e-5)  # long receives
        self.assertEqual(ov.paid_rate("short", 2e-5), -2e-5)  # short receives
        self.assertEqual(ov.paid_rate("short", -2e-5), 2e-5)  # short pays

    def test_bucket_threshold_is_strict(self):
        thr = R.PAID_THRESHOLD_PER_HOUR
        self.assertEqual(thr, 1e-5)  # 0.001%/hr, pre-registered
        self.assertEqual(ov.bucket(-1e-9), "receiving")
        self.assertEqual(ov.bucket(0.0), "paying_at_or_below_threshold")
        self.assertEqual(ov.bucket(thr), "paying_at_or_below_threshold")
        self.assertEqual(ov.bucket(thr * 1.0001), "paying_above_threshold")


class TestAnnotate(unittest.TestCase):
    def setUp(self):
        # Funding stamps at 0,1,2,3h.
        self.funding = {"BTC": (np.array([0, H, 2 * H, 3 * H], dtype=np.int64),
                                np.array([5e-6, 2e-5, -3e-5, 1e-5]))}

    def test_entry_hour_join_and_hold_funding(self):
        tr = trades([{"side": "long", "entry_t": H, "exit_t": 3 * H,
                      "net_pnl": 10.0}])
        ann = ov.annotate_trades(tr, self.funding)
        self.assertEqual(ann.iloc[0]["entry_funding_rate"], 2e-5)
        self.assertEqual(ann.iloc[0]["funding_bucket"], "paying_above_threshold")
        # Hold funding (entry, exit] = rates at 2h,3h = -2e-5 total;
        # long receives: -(-2e-5) * $1000 notional = +$0.02.
        self.assertAlmostEqual(ann.iloc[0]["est_hold_funding_usd"], 0.02, places=9)

    def test_prior_hour_offset(self):
        tr = trades([{"side": "long", "entry_t": H, "exit_t": 3 * H,
                      "net_pnl": 10.0}])
        ann = ov.annotate_trades(tr, self.funding, hour_offset=-1)
        self.assertEqual(ann.iloc[0]["entry_funding_rate"], 5e-6)
        self.assertEqual(ann.iloc[0]["funding_bucket"],
                         "paying_at_or_below_threshold")

    def test_missing_stamp_not_filled(self):
        tr = trades([{"side": "short", "entry_t": 99 * H, "exit_t": 100 * H,
                      "net_pnl": -5.0}])
        ann = ov.annotate_trades(tr, self.funding)
        self.assertEqual(ann.iloc[0]["funding_bucket"], "missing")
        self.assertTrue(np.isnan(ann.iloc[0]["entry_funding_rate"]))


class TestGate(unittest.TestCase):
    def _pool(self):
        # Receiving trade wins, expensive-paying trade loses big.
        tr = trades([
            {"side": "short", "entry_t": 0, "exit_t": H, "net_pnl": 100.0},
            {"side": "long", "entry_t": H, "exit_t": 2 * H, "net_pnl": -80.0},
            {"side": "long", "entry_t": 3 * H, "exit_t": 4 * H, "net_pnl": 10.0},
        ])
        funding = {"BTC": (np.array([0, H, 3 * H], dtype=np.int64),
                           np.array([2e-5, 2e-5, 5e-6]))}
        return ov.annotate_trades(tr, funding)

    def test_gated_drops_only_above_threshold(self):
        res = ov.analyse(self._pool())
        self.assertEqual(res["ungated"]["trades"], 3)
        self.assertEqual(res["gated"]["trades"], 2)
        self.assertAlmostEqual(res["ungated"]["net_pnl_usd"], 30.0)
        self.assertAlmostEqual(res["gated"]["net_pnl_usd"], 110.0)
        self.assertTrue(res["gate"]["passes"])

    def test_gate_needs_both_conditions(self):
        # Gated net up but expectancy down (dropped many small wins):
        ungated = {"net_pnl_usd": 100.0, "expectancy_usd": 10.0}
        gated = {"net_pnl_usd": 110.0, "expectancy_usd": 9.0}
        self.assertFalse(ov.evaluate_gate(ungated, gated)["passes"])
        gated2 = {"net_pnl_usd": 90.0, "expectancy_usd": 11.0}
        self.assertFalse(ov.evaluate_gate(ungated, gated2)["passes"])

    def test_summarise_empty(self):
        s = ov.summarise(trades([]).reindex(columns=[
            "net_pnl", "gross_pnl", "fees_usd", "exit_t"]))
        self.assertEqual(s["trades"], 0)
        self.assertEqual(s["expectancy_usd"], 0.0)


if __name__ == "__main__":
    unittest.main()
