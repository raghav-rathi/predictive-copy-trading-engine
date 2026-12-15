"""Unit tests for carry_coin_concentration (synthetic, no network)."""
import unittest

import numpy as np

from strategies.carry_coin_concentration import risk as R
from strategies.carry_coin_concentration.concentration import (
    analyze, audit_series)

H = R.HOUR_MS
N = int((R.WINDOW_END_MS - R.WINDOW_START_MS) / H)


def _series(rate, n=N, start=R.WINDOW_START_MS):
    t = start + np.arange(n, dtype=np.int64) * H
    return t, np.full(n, float(rate))


class TestConcentration(unittest.TestCase):
    def test_equal_coins_pass(self):
        # 1e-5/h = 8.76% gross APR each; LOCO at 2% drag > 0.
        a = analyze({c: _series(1e-5) for c in R.COINS})
        self.assertTrue(a["gate"]["passes"])
        for c in R.COINS:
            self.assertAlmostEqual(a["per_coin"][c]["income_share"],
                                   1 / 3, places=6)
            self.assertAlmostEqual(a["per_coin"][c]["gross_apr_pct"],
                                   8.76, places=2)

    def test_dominant_coin_fails_share(self):
        series = {"BTC": _series(1e-6), "ETH": _series(1e-6),
                  "HYPE": _series(2e-5)}
        a = analyze(series)
        self.assertGreater(a["gate"]["max_income_share"], 0.60)
        self.assertFalse(a["gate"]["passes"])

    def test_negative_loco_fails(self):
        series = {"BTC": _series(-1e-5), "ETH": _series(-1e-5),
                  "HYPE": _series(3e-5)}
        a = analyze(series)
        self.assertFalse(a["gate"]["all_loco_positive"])
        self.assertFalse(a["gate"]["passes"])

    def test_window_binding_excludes_pre_window(self):
        # Pre-window rows (cache starts earlier) must not count.
        t, r = _series(1e-5, n=N + 100,
                       start=R.WINDOW_START_MS - 100 * H)
        r[:100] = 1.0  # absurd pre-window funding, excluded
        a = audit_series("BTC", t, r)
        self.assertEqual(a["hours_in_window"], N)
        self.assertAlmostEqual(a["gross_apr_pct"], 8.76, places=2)

    def test_negative_share_and_drag_ordering(self):
        t = R.WINDOW_START_MS + np.arange(N, dtype=np.int64) * H
        r = np.where(np.arange(N) % 4 == 0, -1e-5, 1e-5)
        a = audit_series("BTC", t, r)
        self.assertAlmostEqual(a["negative_share"], 0.25, places=3)
        s = a["scenarios"]
        self.assertGreater(s["drag_0pct"]["net_apr_pct"],
                           s["drag_2pct"]["net_apr_pct"])
        self.assertGreater(s["drag_2pct"]["net_apr_pct"],
                           s["drag_5pct"]["net_apr_pct"])
        self.assertAlmostEqual(
            s["drag_0pct"]["net_apr_pct"] - s["drag_2pct"]["net_apr_pct"],
            2.0, places=6)

    def test_loco_is_mean_of_remaining(self):
        series = {"BTC": _series(0.0), "ETH": _series(2e-5),
                  "HYPE": _series(2e-5)}
        a = analyze(series)
        # excl_BTC basket rate = 2e-5/h -> 17.52% gross APR.
        self.assertAlmostEqual(
            a["leave_one_coin_out"]["excl_BTC"]["gross_apr_pct"],
            17.52, places=2)


if __name__ == "__main__":
    unittest.main()
