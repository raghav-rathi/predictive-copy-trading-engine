"""Synthetic tests for winner_information_ratio. No cache/network."""

import math
import unittest

import numpy as np
import pandas as pd

from strategies.winner_information_ratio import risk as R
from strategies.winner_information_ratio.information_ratio import (
    analyze, daily_series, information_ratio)

H = 3_600_000
D = 24 * H
START = 1773525600000  # 2026-03-14 22:00 UTC


def btc_frame(closes, first_open=None):
    """One bar per day at 00:00 UTC starting day after START's day
    boundary alignment: use exact UTC midnights."""
    base = (START // D) * D
    return pd.DataFrame({
        "t": [base + i * D for i in range(len(closes))],
        "o": [first_open if first_open is not None else closes[0]]
             + list(closes[:-1]),
        "c": closes})


def trades(pnls, day_offsets):
    base = (START // D) * D
    return pd.DataFrame({
        "net_pnl": pnls, "gross_pnl": pnls,
        "fees_usd": [0.0] * len(pnls),
        "entry_t": [base + d * D for d in day_offsets],
        "exit_t": [base + d * D + H for d in day_offsets],
        "coin": ["BTC"] * len(pnls)})


class TestDailySeries(unittest.TestCase):
    def test_benchmark_close_to_close(self):
        # closes 100 -> 110 -> 99: bench day0 (110? no: first day
        # close/open-1) with open=100: 0; day1 +10% = +$1000;
        # day2 -10% = -$1000 on $10k.
        ds = daily_series(trades([], []), btc_frame([100, 110, 99],
                                                    first_open=100))
        np.testing.assert_allclose(ds["benchmark"], [0, 1000, -1000])

    def test_zero_filled_pooled(self):
        ds = daily_series(trades([50.0, -20.0], [0, 2]),
                          btc_frame([100, 100, 100]))
        np.testing.assert_allclose(ds["pooled"], [50, 0, -20])
        np.testing.assert_allclose(ds["benchmark"], [0, 0, 0])

    def test_same_day_trades_sum(self):
        ds = daily_series(trades([10.0, 15.0, -5.0], [1, 1, 1]),
                          btc_frame([100, 100]))
        self.assertEqual(ds["pooled"][1], 20.0)


class TestIR(unittest.TestCase):
    def test_known_value(self):
        x = np.array([10.0, 20.0, 30.0])  # mean 20, sd 10
        self.assertAlmostEqual(information_ratio(x),
                               2.0 * math.sqrt(365))

    def test_zero_sd_none(self):
        self.assertIsNone(information_ratio(np.array([5.0, 5.0])))

    def test_too_short_none(self):
        self.assertIsNone(information_ratio(np.array([5.0])))


class TestAnalyze(unittest.TestCase):
    def test_strong_book_passes(self):
        # Flat BTC (bench 0), pooled +$100 most days with noise:
        # IR huge.
        rng = np.random.default_rng(1)
        days = 60
        pnls = (100 + rng.normal(0, 10, days)).tolist()
        a = analyze(trades(pnls, list(range(days))),
                    btc_frame([100.0] * days))
        self.assertTrue(a["gate"]["passes"], a["gate"])
        self.assertGreater(a["information_ratio"], R.GATE_MIN_IR)
        self.assertEqual(a["days"], days)

    def test_losing_book_fails(self):
        rng = np.random.default_rng(1)
        days = 60
        pnls = (-50 + rng.normal(0, 10, days)).tolist()
        a = analyze(trades(pnls, list(range(days))),
                    btc_frame([100.0] * days))
        self.assertFalse(a["gate"]["passes"])
        self.assertLess(a["information_ratio"], 0)

    def test_beta_and_corr_perfect_tracking(self):
        # Pooled exactly = benchmark: corr 1, beta 1, excess 0.
        closes = [100, 110, 99, 108.9]
        bench = [0, 1000, -1000, 1000]
        pnls = bench * 10
        offs = [0, 1, 2, 3] * 10
        a = analyze(trades([float(p) for p in pnls], offs),
                    btc_frame(closes, first_open=100))
        # pooled daily = 10x bench daily
        self.assertAlmostEqual(a["correlation_pooled_benchmark"], 1.0)
        self.assertAlmostEqual(a["beta_pooled_vs_benchmark"], 10.0)

    def test_too_few_trades_fails_closed(self):
        a = analyze(trades([1000.0] * 5, [0, 1, 2, 3, 4]),
                    btc_frame([100.0] * 5))
        self.assertFalse(a["gate"]["passes"])
        self.assertEqual(a["gate"]["reason"], "too few trades")

    def test_tracking_error_reported(self):
        a = analyze(trades([10.0, -10.0] * 20,
                           [i % 4 for i in range(40)]),
                    btc_frame([100.0] * 4))
        self.assertGreater(a["excess_daily"]["tracking_error_usd"], 0)
        self.assertAlmostEqual(
            a["excess_daily"]["tracking_error_annualized_usd"],
            a["excess_daily"]["tracking_error_usd"] * math.sqrt(365))


if __name__ == "__main__":
    unittest.main()
