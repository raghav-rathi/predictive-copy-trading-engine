"""Synthetic tests for winner_ulcer_index. No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_ulcer_index.ulcer_index import (
    analyze, daily_equity, drawdown_pct, ulcer_index, ulcer_stats)

D = 86_400_000
START = 1773525600000


def frame(pnls, underlying=None, step_days=1):
    n = len(pnls)
    df = pd.DataFrame({"net_pnl": pnls, "gross_pnl": pnls,
                       "fees_usd": [0.0] * n,
                       "entry_t": [START + i * step_days * D for i in range(n)],
                       "exit_t": [START + (i + 1) * step_days * D
                                  for i in range(n)],
                       "coin": ["BTC"] * n})
    if underlying:
        df["underlying"] = underlying
    return df


class TestUlcerPrimitives(unittest.TestCase):
    def test_monotone_up_zero_ulcer(self):
        self.assertEqual(ulcer_index(np.array([100.0, 110.0, 120.0])), 0.0)

    def test_known_drawdown(self):
        dd = drawdown_pct(np.array([100.0, 90.0, 100.0]))
        self.assertAlmostEqual(dd[1], 10.0)
        self.assertAlmostEqual(
            ulcer_index(np.array([100.0, 90.0, 100.0])),
            float(np.sqrt(100.0 / 3.0)))

    def test_duration_penalised(self):
        brief = np.array([100.0, 90.0] + [100.0] * 8)
        long = np.array([100.0] + [90.0] * 8 + [100.0])
        self.assertGreater(ulcer_index(long), ulcer_index(brief))

    def test_daily_equity_forward_fills(self):
        days, eq = daily_equity(frame([100.0, 50.0], step_days=3))
        self.assertEqual(len(eq), 4)  # exit days 3 and 6 -> span 4
        self.assertAlmostEqual(eq[-1], 60150.0)

    def test_empty(self):
        self.assertEqual(len(drawdown_pct(np.array([]))), 0)
        self.assertEqual(ulcer_index(np.array([])), 0.0)
        self.assertIsNone(ulcer_stats(frame([]))["ulcer_pct"])


class TestAnalyze(unittest.TestCase):
    def test_steady_growth_passes(self):
        a = analyze(frame([80.0] * 200))
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertEqual(a["pooled"]["ulcer_pct"], 0.0)

    def test_deep_long_drawdown_fails(self):
        pnls = [200.0] * 20 + [-150.0] * 60 + [30.0] * 120
        a = analyze(frame(pnls))
        self.assertFalse(a["gate"]["passes"])
        self.assertGreater(a["pooled"]["underwater_day_share"], 0.5)

    def test_too_few_trades_fails_closed(self):
        a = analyze(frame([100.0] * 10))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_by_underlying_split(self):
        a = analyze(frame([100.0, -10.0] * 20,
                          underlying=["dow", "hammer"] * 20))
        self.assertEqual(set(a["by_underlying"]), {"dow", "hammer"})

    def test_martin_none_when_no_drawdown(self):
        s = ulcer_stats(frame([50.0] * 40))
        self.assertIsNone(s["martin_ratio"])


if __name__ == "__main__":
    unittest.main()
