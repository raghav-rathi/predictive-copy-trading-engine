"""Synthetic tests for winner_volatility_at_entry_quintiles.
No cache/network."""

import math
import unittest

import numpy as np
import pandas as pd

from strategies.winner_volatility_at_entry_quintiles.vol_quintiles import (
    analyze, bucket_stats, trailing_vol)

H = 3_600_000
T0 = 1773525600000


def candles(n=200, step=0.001):
    """Alternating +/-step log returns -> known stdev."""
    rets = np.array([step if i % 2 == 0 else -step
                     for i in range(n - 1)])
    closes = 100.0 * np.exp(np.concatenate([[0.0], np.cumsum(rets)]))
    return pd.DataFrame({"t": T0 + H * np.arange(n), "c": closes})


def trades(rows):
    """rows: (entry_offset_h, net_pnl)."""
    return pd.DataFrame({
        "coin": ["BTC"] * len(rows),
        "underlying": ["hammer"] * len(rows),
        "side": ["long"] * len(rows),
        "entry_t": [T0 + h * H for h, _ in rows],
        "exit_t": [T0 + (h + 1) * H for h, _ in rows],
        "net_pnl": [p for _, p in rows],
        "gross_pnl": [p for _, p in rows],
        "fees_usd": [0.0] * len(rows),
        "qty": [1.0] * len(rows),
        "entry_px": [100.0] * len(rows),
        "exit_px": [100.0] * len(rows),
    })


class TestTrailingVol(unittest.TestCase):
    def test_known_alternating_vol(self):
        df = candles()
        v = trailing_vol(df["t"].to_numpy(), df["c"].to_numpy(),
                         T0 + 100 * H)
        # 72 returns: 36 at +0.001, 36 at -0.001 (signs may flip);
        # stdev ddof=1 = 0.001*sqrt(72/71), annualized.
        expected = 0.001 * math.sqrt(72 / 71) * math.sqrt(24 * 365)
        self.assertAlmostEqual(v, expected, places=10)

    def test_insufficient_history_none(self):
        df = candles()
        self.assertIsNone(trailing_vol(
            df["t"].to_numpy(), df["c"].to_numpy(), T0 + 72 * H))
        self.assertIsNotNone(trailing_vol(
            df["t"].to_numpy(), df["c"].to_numpy(), T0 + 73 * H))

    def test_gap_none(self):
        df = candles().drop(index=50).reset_index(drop=True)
        self.assertIsNone(trailing_vol(
            df["t"].to_numpy(), df["c"].to_numpy(), T0 + 100 * H))


class TestBucketStats(unittest.TestCase):
    def test_known(self):
        s = bucket_stats([100.0, -50.0, 50.0])
        self.assertEqual(s["trades"], 3)
        self.assertAlmostEqual(s["net_pnl_usd"], 100.0)
        self.assertAlmostEqual(s["profit_factor"], 3.0)
        self.assertAlmostEqual(s["win_rate"], 2 / 3)

    def test_no_losses_pf_none(self):
        self.assertIsNone(bucket_stats([10.0, 5.0])["profit_factor"])


class TestAnalyze(unittest.TestCase):
    def _book(self, pnl_by_quintile):
        # 50 trades, vol increasing with entry offset via growing
        # step is complex; instead use 5 coins-worth of synthetic
        # candle sets is overkill — use entry offsets on one series
        # whose vol is constant, so quintiles are entry order.
        rows = []
        for qi, pnl in enumerate(pnl_by_quintile):
            rows += [(80 + qi * 10 + j, pnl) for j in range(10)]
        return trades(rows)

    def test_pass_case(self):
        a = analyze(self._book([10.0] * 5), {"BTC": candles(300)})
        self.assertEqual(a["included_trades"], 50)
        self.assertEqual([q["trades"] for q in a["quintiles"]],
                         [10] * 5)
        self.assertAlmostEqual(
            a["gate"]["top_quintile_net_share"], 0.2)
        self.assertTrue(a["gate"]["passes"])

    def test_top_quintile_concentration_fails(self):
        a = analyze(self._book([1.0, 1.0, 1.0, 1.0, 100.0]),
                    {"BTC": candles(300)})
        self.assertGreater(a["gate"]["top_quintile_net_share"], 0.6)
        self.assertFalse(a["gate"]["passes"])

    def test_few_positive_quintiles_fails(self):
        a = analyze(self._book([-5.0, -5.0, -5.0, 10.0, 10.0]),
                    {"BTC": candles(300)})
        self.assertEqual(
            a["gate"]["positive_expectancy_quintiles"], 2)
        self.assertFalse(a["gate"]["passes"])

    def test_early_trades_excluded_and_counted(self):
        rows = [(10, 999.0)] + [(80 + j, 10.0) for j in range(50)]
        a = analyze(trades(rows), {"BTC": candles(300)})
        self.assertEqual(a["excluded_no_full_window"], 1)
        self.assertAlmostEqual(a["excluded_net_pnl_usd"], 999.0)
        self.assertEqual(a["included_trades"], 50)

    def test_too_few_fails_closed(self):
        a = analyze(trades([(80 + j, 10.0) for j in range(10)]),
                    {"BTC": candles(300)})
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])


if __name__ == "__main__":
    unittest.main()
