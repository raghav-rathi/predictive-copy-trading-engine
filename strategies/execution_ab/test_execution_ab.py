"""Unit tests for execution_ab (batch 57).

No network access: latency tests use a fake ``post`` callable or
fake samples; backtest tests use tiny synthetic frames.
Run from repo root:
    python3 -m unittest discover -s strategies/execution_ab -t .
"""

import math
import unittest

import numpy as np
import pandas as pd

from strategies.base import RiskConfig
from strategies.backtest import run_backtest
from strategies.day_of_week_effect import risk as dow_risk
from strategies.execution_ab import ab, latency
from strategies.execution_ab.cost_models import (
    COST_MODELS,
    MAKER_HAIRCUT,
    MAKER_HAIRCUT_2BP,
    MAKER_NAIVE,
    SENSITIVITY_MODEL,
    TAKER,
    round_trip_bp,
    with_costs,
)


def _synthetic_frame(n: int = 60) -> pd.DataFrame:
    """Trending-up 1h frame with one long trade signalled.

    long_entry on bar 20 (executes bar 21 open), long_exit on bar
    40 (executes bar 41 open). Prices rise ~1%/bar, so the trade
    wins gross; fees are the only thing that varies by model.
    Signals sit past bar 14 so ATR(14) is valid at entry.
    """
    t = np.arange(1773525600000, 1773525600000 + n * 3_600_000, 3_600_000)
    c = 100.0 * (1.01 ** np.arange(n))
    df = pd.DataFrame(
        {
            "t": t,
            "o": c * 0.999,
            "h": c * 1.002,
            "l": c * 0.998,
            "c": c,
            "v": np.ones(n),
        }
    )
    df["long_entry"] = False
    df["short_entry"] = False
    df["long_exit"] = False
    df["short_exit"] = False
    df.loc[20, "long_entry"] = True
    df.loc[40, "long_exit"] = True
    return df


class TestCostModels(unittest.TestCase):
    def test_round_trip_bp(self):
        self.assertAlmostEqual(TAKER.round_trip_bp, 11.0)
        self.assertAlmostEqual(MAKER_NAIVE.round_trip_bp, 3.0)
        self.assertAlmostEqual(MAKER_HAIRCUT.round_trip_bp, 9.0)
        self.assertAlmostEqual(MAKER_HAIRCUT_2BP.round_trip_bp, 7.0)
        self.assertAlmostEqual(round_trip_bp(0.00045, 0.0001), 11.0)

    def test_per_side_bp(self):
        self.assertAlmostEqual(TAKER.per_side_bp, 5.5)
        self.assertAlmostEqual(MAKER_HAIRCUT.per_side_bp, 4.5)

    def test_ab_model_order(self):
        self.assertEqual([m.name for m in COST_MODELS],
                         ["taker", "maker_naive", "maker_haircut"])
        self.assertIs(SENSITIVITY_MODEL, MAKER_HAIRCUT_2BP)

    def test_with_costs_preserves_everything_else(self):
        base = dow_risk.RISK
        for model in COST_MODELS:
            r = with_costs(base, model)
            self.assertEqual(r.fee_rate, model.fee_rate)
            self.assertEqual(r.slippage_rate, model.slippage_rate)
            for field in ("atr_window", "stop_atr_mult", "trail_atr_mult",
                          "target_atr_mult", "max_hold_bars", "risk_frac",
                          "max_leverage", "allow_longs", "allow_shorts"):
                self.assertEqual(getattr(r, field), getattr(base, field),
                                 f"{model.name}: {field} changed")
        # The base config itself is untouched.
        self.assertEqual(base.fee_rate, 0.00045)
        self.assertEqual(base.slippage_rate, 0.0001)


class TestLatency(unittest.TestCase):
    def test_summarize_fake_samples(self):
        stats = latency.summarize([10.0, 20.0, 30.0, 40.0, 50.0,
                                   60.0, 70.0, 80.0, 90.0, 100.0])
        self.assertEqual(stats["count"], 10)
        self.assertEqual(stats["min"], 10.0)
        self.assertEqual(stats["median"], 55.0)
        self.assertAlmostEqual(stats["p95"], 95.5)  # linear interp
        self.assertEqual(stats["mean"], 55.0)
        self.assertEqual(stats["max"], 100.0)

    def test_summarize_empty(self):
        self.assertEqual(latency.summarize([])["count"], 0)

    def test_measure_once_fake_post_no_network(self):
        calls = []

        def fake_post(url, timeout):
            calls.append((url, timeout))
            return b'{"BTC": "1"}'

        sample = latency.measure_once(n=5, post=fake_post)
        self.assertEqual(sample.n, 5)
        self.assertEqual(len(calls), 5)
        self.assertTrue(all(u == latency.INFO_URL for u, _ in calls))
        self.assertTrue(all(x >= 0.0 for x in sample.samples_ms))
        self.assertEqual(sample.stats["count"], 5)

    def test_websocket_ack_deferred(self):
        out = latency.websocket_ack_timing()
        self.assertFalse(out["measured"])
        self.assertIn("deferred", out["reason"].lower())
        self.assertIn("wss://api.hyperliquid.xyz/ws", out["reason"])

    def test_seven_day_plan_present(self):
        plan = latency.seven_day_plan()
        self.assertIn("7-day", plan)
        self.assertIn("measure_once", plan)


class TestAB(unittest.TestCase):
    def test_fees_scale_with_cost_model_same_trades(self):
        """Same signals, same trades: fees must scale exactly with
        (fee+slip) per side, and gross must be identical."""
        df = _synthetic_frame()
        base = RiskConfig(stop_atr_mult=2.0, trail_atr_mult=3.0,
                          max_hold_bars=120, risk_frac=0.01,
                          max_leverage=3.0)
        results = {}
        for model in COST_MODELS:
            res = run_backtest(df, with_costs(base, model),
                               coin="BTC", warmup=0, use_funding=False)
            results[model.name] = res
            self.assertEqual(len(res.trades), 1)
        gross = {k: v.trades["gross_pnl"].sum() for k, v in results.items()}
        self.assertAlmostEqual(gross["taker"], gross["maker_haircut"])
        self.assertAlmostEqual(gross["taker"], gross["maker_naive"])
        fees = {k: v.trades["fees_usd"].sum() for k, v in results.items()}
        # taker (0.00055/side) / haircut (0.00045/side) = 11/9
        self.assertAlmostEqual(fees["taker"] / fees["maker_haircut"],
                               11.0 / 9.0, places=6)
        # naive (0.00015/side) / haircut (0.00045/side) = 1/3
        self.assertAlmostEqual(fees["maker_naive"] / fees["maker_haircut"],
                               1.0 / 3.0, places=6)
        # Cheaper execution never hurts net on identical trades.
        nets = {k: v.trades["net_pnl"].sum() for k, v in results.items()}
        self.assertGreater(nets["maker_naive"], nets["maker_haircut"])
        self.assertGreater(nets["maker_haircut"], nets["taker"])

    def test_graduation_verdict(self):
        self.assertEqual(ab.graduation_verdict(1.0), "GRADUATE")
        self.assertEqual(ab.graduation_verdict(0.0), "NO-GO")
        self.assertEqual(ab.graduation_verdict(-100.0), "NO-GO")

    def test_sharpe_maxdd_helper(self):
        eq = pd.Series([10_000.0, 11_000.0, 10_500.0, 12_000.0])
        sharpe, maxdd = ab._sharpe_maxdd(eq)
        self.assertTrue(math.isfinite(sharpe))
        self.assertAlmostEqual(maxdd, -4.545454545454546, places=6)

    def test_window_constants(self):
        self.assertEqual(ab.START_MS, 1773525600000)
        self.assertEqual(ab.END_MS, 1796565600000)
        self.assertEqual(ab.COINS, ["BTC", "ETH", "HYPE"])
        self.assertEqual(set(ab.STRATEGIES),
                         {"day_of_week_effect", "hammer",
                          "pmo_price_momentum"})

    def test_each_strategy_warmup_comes_from_its_risk(self):
        from strategies.hammer import risk as ham_risk
        from strategies.pmo_price_momentum import risk as pmo_risk

        self.assertEqual(dow_risk.WARMUP, 30)
        self.assertEqual(ham_risk.WARMUP, 60)
        self.assertEqual(pmo_risk.WARMUP, 150)


if __name__ == "__main__":
    unittest.main()
