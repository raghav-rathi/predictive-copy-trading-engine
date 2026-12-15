"""Unit tests for winner_trade_size_sensitivity (synthetic)."""
import unittest

import pandas as pd

from strategies.winner_trade_size_sensitivity import risk as R
from strategies.winner_trade_size_sensitivity.size_sensitivity import (
    analyze, scale_metrics)


def _trades(pnls):
    out = []
    for i, net in enumerate(pnls):
        t = (i + 1) * 86_400_000
        out.append({"underlying": "hammer", "coin": "BTC", "side": "long",
                    "entry_t": t - 3_600_000, "exit_t": t,
                    "exit_reason": "signal", "entry_px": 100.0, "qty": 10.0,
                    "net_pnl": float(net), "gross_pnl": float(net) + 1.0,
                    "fees_usd": 1.0})
    return pd.DataFrame(out)


class TestSizeSensitivity(unittest.TestCase):
    def test_scaled_risk_only_risk_frac(self):
        base = R.RISK_DOWE_HAIRCUT
        scaled = R.scaled_risk(base, 2.0)
        self.assertAlmostEqual(scaled.risk_frac, 2 * base.risk_frac)
        self.assertEqual(scaled.max_leverage, base.max_leverage)
        self.assertEqual(scaled.fee_rate, base.fee_rate)

    def test_perfect_linearity_passes(self):
        base = [100, -40, 60, -20]
        a = analyze({0.5: _trades([x / 2 for x in base]),
                     1.0: _trades(base),
                     2.0: _trades([2 * x for x in base])})
        self.assertTrue(a["gate"]["passes"])
        self.assertAlmostEqual(
            a["deviations"]["2.0x"]["net_deviation_pct"], 0.0)
        # maxDD % of deployed base invariant under linearity
        self.assertAlmostEqual(
            a["per_scale"]["2.0x"]["max_dd_pct_of_deployed"],
            a["per_scale"]["1.0x"]["max_dd_pct_of_deployed"])

    def test_nonlinear_net_fails(self):
        base = [100, -40, 60, -20]
        a = analyze({0.5: _trades([x / 2 for x in base]),
                     1.0: _trades(base),
                     2.0: _trades([1.5 * x for x in base])})
        self.assertFalse(a["gate"]["passes"])

    def test_pf_shift_fails(self):
        a = analyze({1.0: _trades([100, -50]),
                     2.0: _trades([300, -50])})  # net ok-ish, PF jumps
        self.assertFalse(a["gate"]["passes"])

    def test_scale_metrics_expectancy_per_dollar(self):
        m1 = scale_metrics(_trades([100, -50]), 1.0)
        m2 = scale_metrics(_trades([200, -100]), 2.0)
        self.assertAlmostEqual(m1["expectancy_per_deployed_dollar"],
                               m2["expectancy_per_deployed_dollar"])

    def test_empty_fails_closed(self):
        self.assertFalse(analyze({1.0: _trades([])})["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
