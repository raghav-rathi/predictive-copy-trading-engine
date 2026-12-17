"""Synthetic tests for carry_breakeven_drag. No cache/network."""

import unittest

import numpy as np

from strategies.carry_breakeven_drag import risk as R
from strategies.carry_breakeven_drag.breakeven import (
    analyze, audit_series, breakeven_drag_pct)

H = R.HOUR_MS
T0 = R.WINDOW_START_MS
N = 24 * 30  # 30 days of hourly funding inside the window


def series(rate):
    t = T0 + np.arange(N) * H
    return t, np.full(N, rate)


class TestBreakevenDrag(unittest.TestCase):
    def test_breakeven_affine_exact(self):
        self.assertAlmostEqual(breakeven_drag_pct(10.0, 0.5, 4.5), 5.0)
        self.assertAlmostEqual(breakeven_drag_pct(3.0, 0.5, 4.5), -2.0)

    def test_audit_series_math(self):
        # 0.001%/hr = 8.76% gross APR over a full window; here the
        # window is the full batch window, so gross APR scales by
        # coverage: sum = N*1e-5, years = window_hours/8760.
        a = audit_series("BTC", *series(1e-5))
        years = (R.WINDOW_END_MS - R.WINDOW_START_MS) / H / 8760.0
        self.assertAlmostEqual(a["gross_apr_pct"],
                               N * 1e-5 / years * 100.0, places=9)
        self.assertAlmostEqual(
            a["breakeven_drag_zero_pct"] - a["breakeven_drag_at_target_pct"],
            R.GATE_TARGET_APR_PCT, places=9)
        self.assertAlmostEqual(
            a["sweep"]["drag_2pct"]["net_apr_pct"],
            a["breakeven_drag_zero_pct"] - 2.0, places=9)

    def test_rich_funding_passes(self):
        # ~0.002%/hr each coin over 30d inside a ~278d window is
        # still >6.5% gross APR annualised on window years? No:
        # gross sum = 720*2e-5=1.44% over 0.76y = 1.9% APR. Use a
        # rate that truly clears: 2e-4/hr.
        res = analyze({c: series(2e-4) for c in R.COINS})
        self.assertTrue(res["gate"]["passes"])
        self.assertGreater(res["basket"]["breakeven_drag_at_target_pct"], 2.0)

    def test_thin_funding_fails(self):
        res = analyze({c: series(1e-6) for c in R.COINS})
        self.assertFalse(res["gate"]["passes"])

    def test_negative_coin_fails_second_leg(self):
        s = {c: series(2e-4) for c in R.COINS}
        s["HYPE"] = series(-2e-4)
        res = analyze(s)
        self.assertFalse(res["gate"]["all_coins_positive_breakeven"])
        self.assertFalse(res["gate"]["passes"])

    def test_window_binding_excludes_outside(self):
        t, r = series(1e-5)
        t2 = np.concatenate([t, [R.WINDOW_END_MS + H]])
        r2 = np.concatenate([r, [1.0]])
        a = audit_series("BTC", t2, r2)
        self.assertEqual(a["hours_in_window"], N)


if __name__ == "__main__":
    unittest.main()
