"""Synthetic tests for winner_btc_trend_regime_split. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_btc_trend_regime_split.btc_trend_regime import (
    analyze, bucket_stats, regime_for_return, trailing_returns)
from strategies.winner_btc_trend_regime_split import risk as R

HOUR = 3_600_000
T0 = R.START_MS


def btc_series(closes_by_day):
    """Hourly BTC bars from T0; closes_by_day[d] is day d's close."""
    t, c = [], []
    for d, close in enumerate(closes_by_day):
        for h in range(24):
            t.append(T0 + (d * 24 + h) * HOUR)
            c.append(float(close))
    return np.array(t), np.array(c)


def frame(rows):
    """rows: list of (entry_day_offset, net_pnl)."""
    n = len(rows)
    entry = [T0 + int(d * 24) * HOUR for d, _ in rows]
    return pd.DataFrame({
        "net_pnl": [r[1] for r in rows],
        "gross_pnl": [r[1] for r in rows],
        "fees_usd": [0.0] * n,
        "entry_t": entry,
        "exit_t": [e + HOUR for e in entry],
        "coin": ["BTC"] * n})


class TestRegimeForReturn(unittest.TestCase):
    def test_thresholds_strict(self):
        self.assertEqual(regime_for_return(0.051), "up")
        self.assertEqual(regime_for_return(0.05), "flat")
        self.assertEqual(regime_for_return(0.0), "flat")
        self.assertEqual(regime_for_return(-0.05), "flat")
        self.assertEqual(regime_for_return(-0.051), "down")
        self.assertEqual(regime_for_return(float("nan")), "unknown")
        self.assertEqual(regime_for_return(None), "unknown")


class TestTrailingReturns(unittest.TestCase):
    def test_known_return_and_unknown_early(self):
        # Day 0 close 100, day 30 close 110 -> +10% at day-30 entry.
        closes = [100.0] * 30 + [110.0] * 10
        t, c = btc_series(closes)
        rets = trailing_returns(
            [T0 + 30 * 24 * HOUR, T0 + 10 * 24 * HOUR], t, c)
        self.assertAlmostEqual(rets[0], 0.10)
        self.assertTrue(np.isnan(rets[1]))  # no 30d lookback in cache


class TestBucketStats(unittest.TestCase):
    def test_known_values(self):
        s = bucket_stats([100.0, -50.0, 50.0, -25.0])
        self.assertEqual(s["trades"], 4)
        self.assertAlmostEqual(s["win_rate"], 0.5)
        self.assertAlmostEqual(s["profit_factor"], 2.0)
        self.assertAlmostEqual(s["expectancy_usd"], 18.75)
        self.assertIsNone(bucket_stats([10.0])["profit_factor"])


class TestAnalyze(unittest.TestCase):
    def _book(self, up_net, down_net, flat_net=5.0, per=35):
        # BTC: 100 for days 0-29, 120 days 30-59 (entries day 35 see
        # +20% trailing = up), 90 days 60-89 (entries day 65 see
        # 90/120-1 = -25% = down), 92 days 90+ (entries day 95 see
        # 92/90-1 = +2.2% = flat). Early entries day 5 = unknown.
        closes = ([100.0] * 30 + [120.0] * 30 + [90.0] * 30
                  + [92.0] * 30)
        t, c = btc_series(closes)
        rows = ([(35, up_net)] * per + [(65, down_net)] * per
                + [(95, flat_net)] * 10 + [(5, 999.0)] * 3)
        return analyze(frame(rows), t, c)

    def test_both_regimes_positive_passes(self):
        a = self._book(10.0, 8.0)
        self.assertEqual(a["regimes"]["up"]["trades"], 35)
        self.assertEqual(a["regimes"]["down"]["trades"], 35)
        self.assertEqual(a["regimes"]["flat"]["trades"], 10)
        self.assertEqual(a["regimes"]["unknown"]["trades"], 3)
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertAlmostEqual(
            sum(r["net_pnl_usd"] for r in a["regimes"].values()),
            a["net_pnl_usd"])

    def test_down_negative_fails_flat_not_gated(self):
        a = self._book(10.0, -8.0, flat_net=-50.0)
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["failing_regimes"], ["down"])

    def test_short_regime_fails_closed(self):
        a = self._book(10.0, 8.0, per=20)
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(sorted(a["gate"]["short_regimes"]),
                         ["down", "up"])
        self.assertEqual(a["gate"]["reason"],
                         "gated regime with <30 trades")


if __name__ == "__main__":
    unittest.main()
