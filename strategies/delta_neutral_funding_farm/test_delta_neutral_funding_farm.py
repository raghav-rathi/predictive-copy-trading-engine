"""Delta-neutral funding farm tests. Network-free, synthetic data only."""

import importlib.util
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.delta_neutral_funding_farm import indicators, risk, signals
from strategies.delta_neutral_funding_farm.indicators import COINS
from strategies import registry

BASE_T = 1_700_000_000_000
HOUR = 3_600_000


def _funding_df(rate, n=400, start=BASE_T):
    """Constant-rate synthetic funding series."""
    return pd.DataFrame({
        "t": (start + np.arange(n) * HOUR).astype("int64"),
        "funding_rate": np.full(n, rate, dtype=float),
    })


def _grid(n=400, start=BASE_T):
    return pd.DataFrame(
        {"t": (start + np.arange(n) * HOUR).astype("int64")}
    )


def _load_simulate():
    path = os.path.join(os.path.dirname(__file__), "run_backtest.py")
    spec = importlib.util.spec_from_file_location(
        "delta_neutral_funding_farm_run_backtest", path
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.simulate


def _signal_frame(rows):
    """Hand-built indicator frame for signals.add_signals."""
    df = pd.DataFrame(rows)
    return df


class TestFundingFarm(unittest.TestCase):
    def test_registered(self):
        self.assertIn("delta_neutral_funding_farm", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["delta_neutral_funding_farm"]
        self.assertEqual(spec.slug, "delta_neutral_funding_farm")
        self.assertEqual(spec.warmup_bars, 168)
        self.assertIn("djienne", spec.source_url)

    def test_switch_cost_math(self):
        self.assertAlmostEqual(risk.SWITCH_COST_USD, 22.0, places=9)
        self.assertAlmostEqual(risk.OPEN_CLOSE_COST_USD, 11.0, places=9)
        # 2.68 APY points: $22/$10,000 x 8760/720 x 100.
        self.assertAlmostEqual(
            risk.SWITCH_THRESHOLD_APY_PTS, 22 / 10_000 * 8760 / 720 * 100,
            places=9)
        self.assertAlmostEqual(risk.SWITCH_THRESHOLD_APY_PTS, 2.6767, places=3)

    def test_7d_avg_hand_computed_constant(self):
        dfs = {
            "BTC": _funding_df(0.0001),
            "ETH": _funding_df(0.0002),
            "HYPE": _funding_df(0.00005),
        }
        df = indicators.add_indicators(_grid(), funding_dfs=dfs)
        # 168h mean of a constant is the constant.
        self.assertAlmostEqual(df["fund_7d_BTC"].iloc[199], 0.0001, places=12)
        self.assertAlmostEqual(df["fund_7d_ETH"].iloc[199], 0.0002, places=12)
        self.assertAlmostEqual(df["fund_7d_HYPE"].iloc[199], 0.00005, places=12)
        # First 167 bars have no full 168h window.
        self.assertTrue(df["fund_7d_BTC"].iloc[:167].isna().all())
        self.assertFalse(np.isnan(df["fund_7d_BTC"].iloc[167]))

    def test_7d_avg_hand_computed_step(self):
        # ETH: 0 for 168 bars, then 0.0002. At bar 199 the window
        # holds 136 zeros + 32 x 0.0002.
        eth = pd.DataFrame({
            "t": (BASE_T + np.arange(400) * HOUR).astype("int64"),
            "funding_rate": np.concatenate(
                [np.zeros(168), np.full(232, 0.0002)]),
        })
        dfs = {
            "BTC": _funding_df(0.0001),
            "ETH": eth,
            "HYPE": _funding_df(0.00005),
        }
        df = indicators.add_indicators(_grid(), funding_dfs=dfs)
        expect = 32 * 0.0002 / 168
        self.assertAlmostEqual(df["fund_7d_ETH"].iloc[199], expect, places=12)

    def test_funding_rank(self):
        dfs = {
            "BTC": _funding_df(0.0001),
            "ETH": _funding_df(0.0002),
            "HYPE": _funding_df(0.00005),
        }
        df = indicators.add_indicators(_grid(), funding_dfs=dfs)
        self.assertTrue((df["funding_rank"].iloc[167:] == "ETH").all())
        self.assertAlmostEqual(df["fund_7d_top"].iloc[199], 0.0002, places=12)

    def test_7d_avg_valid_from_bar_zero_with_prehistory(self):
        # Funding history starting 200 bars before the grid: the 7d
        # average is valid from the first grid bar (causal, uses
        # only rows with t <= the bar).
        dfs = {
            c: _funding_df(0.0001, n=600, start=BASE_T - 200 * HOUR)
            for c in COINS
        }
        df = indicators.add_indicators(_grid(), funding_dfs=dfs)
        self.assertFalse(df["fund_7d_BTC"].isna().any())
        self.assertAlmostEqual(df["fund_7d_BTC"].iloc[0], 0.0001, places=12)

    def test_missing_funding_raises(self):
        dfs = {
            "BTC": _funding_df(0.0001).iloc[:300],  # stops at bar 299
            "ETH": _funding_df(0.0002),
            "HYPE": _funding_df(0.00005),
        }
        with self.assertRaises(ValueError):
            indicators.add_indicators(_grid(), funding_dfs=dfs)

    def test_signal_columns_bool(self):
        dfs = {
            "BTC": _funding_df(0.0001),
            "ETH": _funding_df(0.0002),
            "HYPE": _funding_df(0.00005),
        }
        df = signals.add_signals(indicators.add_indicators(_grid(), funding_dfs=dfs))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertIn(col, df.columns)
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())
        self.assertFalse(df["short_entry"].any())
        self.assertFalse(df["short_exit"].any())
        self.assertIn("farm_coin", df.columns)
        self.assertIn("farm_action", df.columns)

    def test_open_on_top_positive(self):
        rows = [
            dict(fund_7d_BTC=0.0001, fund_7d_ETH=0.0002, fund_7d_HYPE=0.00005,
                 fund_7d_top=0.0002, funding_rank="ETH"),
            dict(fund_7d_BTC=0.0001, fund_7d_ETH=0.0002, fund_7d_HYPE=0.00005,
                 fund_7d_top=0.0002, funding_rank="ETH"),
        ]
        df = signals.add_signals(_signal_frame(rows))
        self.assertTrue(df["long_entry"].iloc[0])
        self.assertEqual(df["farm_coin"].iloc[0], "ETH")
        self.assertEqual(df["farm_action"].iloc[0], "open")
        self.assertFalse(df["long_entry"].iloc[1])
        self.assertEqual(df["farm_action"].iloc[1], "hold")

    def test_no_open_when_top_not_positive(self):
        rows = [
            dict(fund_7d_BTC=-0.0001, fund_7d_ETH=-0.0002, fund_7d_HYPE=-0.00005,
                 fund_7d_top=-0.00005, funding_rank="HYPE"),
        ]
        df = signals.add_signals(_signal_frame(rows))
        self.assertFalse(df["long_entry"].iloc[0])
        self.assertIsNone(df["farm_coin"].iloc[0])
        self.assertEqual(df["farm_action"].iloc[0], "flat")

    def test_close_when_held_turns_negative(self):
        rows = [
            dict(fund_7d_BTC=0.0001, fund_7d_ETH=0.0002, fund_7d_HYPE=0.00005,
                 fund_7d_top=0.0002, funding_rank="ETH"),
            dict(fund_7d_BTC=0.0001, fund_7d_ETH=-0.00001, fund_7d_HYPE=0.00005,
                 fund_7d_top=0.0001, funding_rank="BTC"),
        ]
        df = signals.add_signals(_signal_frame(rows))
        self.assertTrue(df["long_entry"].iloc[0])
        self.assertTrue(df["long_exit"].iloc[1])
        self.assertFalse(df["long_entry"].iloc[1])
        self.assertIsNone(df["farm_coin"].iloc[1])
        self.assertEqual(df["farm_action"].iloc[1], "close")

    def test_switch_boundary(self):
        # Held ETH at 0.0001. Candidate BTC at 0.00010305 gives a
        # gain of $21.96 over 720h x $10,000 -> NO switch (must
        # beat the $22.00 4-leg cost). BTC at 0.0001031 gives
        # $22.32 -> switch. The exact breakeven gap is
        # $22 / (720 x $10,000) = 3.0556e-6 per hour.
        base = dict(fund_7d_BTC=0.0001, fund_7d_ETH=0.0001, fund_7d_HYPE=0.00005,
                    fund_7d_top=0.0001, funding_rank="ETH")
        below = dict(base, fund_7d_BTC=0.00010305, fund_7d_top=0.00010305,
                     funding_rank="BTC")
        above = dict(base, fund_7d_BTC=0.0001031, fund_7d_top=0.0001031,
                     funding_rank="BTC")
        self.assertAlmostEqual((0.00010305 - 0.0001) * 720 * 10_000, 21.96, places=2)
        self.assertGreater((0.0001031 - 0.0001) * 720 * 10_000, 22.0)

        df_below = signals.add_signals(_signal_frame([base, below]))
        self.assertFalse(df_below["long_exit"].iloc[1])
        self.assertFalse(df_below["long_entry"].iloc[1])
        self.assertEqual(df_below["farm_coin"].iloc[1], "ETH")

        df_above = signals.add_signals(_signal_frame([base, above]))
        self.assertTrue(df_above["long_exit"].iloc[1])
        self.assertTrue(df_above["long_entry"].iloc[1])
        self.assertEqual(df_above["farm_coin"].iloc[1], "BTC")
        self.assertEqual(df_above["farm_action"].iloc[1], "switch")

    def test_simulate_hand_computed(self):
        # Constant funding: BTC 0.0002/hr top the whole window.
        # Open at bar 167 (first valid 7d avg), accrue bars
        # 168..399 = 232h x $10,000 x 0.0002 = $464.00. Fees: open
        # $11 + window-end close $11 = $22. Net $442.00.
        dfs = {
            "BTC": _funding_df(0.0002),
            "ETH": _funding_df(0.0001),
            "HYPE": _funding_df(0.00005),
        }
        df = signals.add_signals(indicators.add_indicators(_grid(), funding_dfs=dfs))
        res = _load_simulate()(df)
        self.assertAlmostEqual(res["funding_earned_usd"], 464.0, places=6)
        self.assertAlmostEqual(res["fees_usd"], 22.0, places=6)
        self.assertAlmostEqual(res["net_usd"], 442.0, places=6)
        self.assertEqual(res["switches"], 0)
        self.assertEqual(res["opens"], 1)
        self.assertEqual(res["invested_hours"], 232)
        self.assertAlmostEqual(res["invested_pct"], 58.0, places=6)
        self.assertAlmostEqual(
            res["apy_pct"], 442 / 10_000 * 8760 / 400 * 100, places=6)
        self.assertEqual(res["per_coin"]["BTC"]["hours"], 232)
        self.assertAlmostEqual(res["per_coin"]["BTC"]["funding_usd"], 464.0, places=6)
        self.assertEqual(res["per_coin"]["ETH"]["hours"], 0)

    def test_simulate_sign_convention_negative_funding(self):
        # All funding negative: farm never opens, nothing earned.
        dfs = {c: _funding_df(-0.0001) for c in COINS}
        df = signals.add_signals(indicators.add_indicators(_grid(), funding_dfs=dfs))
        res = _load_simulate()(df)
        self.assertEqual(res["funding_earned_usd"], 0.0)
        self.assertEqual(res["fees_usd"], 0.0)
        self.assertEqual(res["net_usd"], 0.0)
        self.assertEqual(res["invested_hours"], 0)

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertEqual(risk.RISK.max_leverage, 1.0)
        self.assertIsNone(risk.RISK.trail_atr_mult)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertIsNone(risk.RISK.max_hold_bars)
        self.assertEqual(risk.WARMUP, 168)
        self.assertEqual(risk.AVG_HOURS, 168)
        self.assertEqual(risk.HORIZON_HOURS, 720)
        self.assertEqual(risk.NOTIONAL, 10_000.0)


if __name__ == "__main__":
    unittest.main()
