"""Unit tests for dow_hammer_allocation (synthetic, no network)."""
import unittest

import pandas as pd

from strategies.dow_hammer_allocation.allocation import (
    allocation_metrics, analyze, inverse_vol_weight)


def _trades(dow_pnls, hammer_pnls):
    out, i = [], 0
    for slug, pnls in (("day_of_week_effect", dow_pnls),
                       ("hammer", hammer_pnls)):
        for net in pnls:
            i += 1
            t = i * 86_400_000
            out.append({"underlying": slug, "coin": "BTC", "side": "long",
                        "entry_t": t - 3_600_000, "exit_t": t,
                        "exit_reason": "signal", "net_pnl": float(net),
                        "gross_pnl": float(net) + 1.0, "fees_usd": 1.0})
    return pd.DataFrame(out)


class TestAllocation(unittest.TestCase):
    def test_baseline_equals_pooled(self):
        tr = _trades([100, -50], [200, -20])
        m = allocation_metrics(tr, 0.5)
        self.assertAlmostEqual(m["net_pnl_usd"], 230.0)

    def test_full_weight_doubles_underlying(self):
        tr = _trades([100, -50], [200, -20])
        self.assertAlmostEqual(
            allocation_metrics(tr, 1.0)["net_pnl_usd"], 100.0)  # 2*(100-50)
        self.assertAlmostEqual(
            allocation_metrics(tr, 0.0)["net_pnl_usd"], 360.0)  # 2*(200-20)

    def test_inverse_vol_favors_quieter(self):
        tr = _trades([10, 12, 11, 9], [500, -400, 300, -200])
        iv = inverse_vol_weight(tr)
        self.assertGreater(iv["dow_weight"], 0.9)
        self.assertTrue(iv["in_sample"])

    def test_gate_passes_when_tilt_helps(self):
        # hammer: big drawdown, modest net; dow: steady gains.
        tr = _trades([100] * 10, [1000, -900, 100])
        a = analyze(tr)
        self.assertTrue(a["gate"]["passes"])

    def test_gate_fails_when_baseline_best(self):
        tr = _trades([100, -10] * 5, [100, -10] * 5)
        self.assertFalse(analyze(tr)["gate"]["passes"])

    def test_empty_fails_closed(self):
        self.assertFalse(analyze(_trades([], []))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
