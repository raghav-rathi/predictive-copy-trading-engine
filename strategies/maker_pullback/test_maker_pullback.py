"""Unit tests for maker_pullback. No network access, no file reads.

Run from repo root:
    python3 -m unittest discover -s strategies/maker_pullback -t .
"""

import unittest

import numpy as np
import pandas as pd

from strategies.maker_pullback import engine, indicators, risk, signals

T0 = 1773525600000  # 2026-03-14 22:00 UTC
HOUR = 3_600_000


def _frame(n_bars=120, price=100.0, volume=100.0):
    """Flat 1h bars: range 2, zero body, constant volume."""
    t = np.arange(n_bars) * HOUR + T0
    return pd.DataFrame(
        {
            "t": t,
            "o": np.full(n_bars, price),
            "h": np.full(n_bars, price + 1.0),
            "l": np.full(n_bars, price - 1.0),
            "c": np.full(n_bars, price),
            "v": np.full(n_bars, volume),
        }
    )


def _engine_frame(n_bars=120):
    """Frame with indicator/signal columns preset for engine tests.

    EMA 100, ATR 2, VWAP 100 flat. No setups by default; tests set
    long_setup/short_setup where needed.
    """
    df = _frame(n_bars)
    df["ema50"] = 100.0
    df["atr14"] = 2.0
    df["vwap_day"] = 100.0
    df["long_setup"] = False
    df["short_setup"] = False
    return df


class TestIndicators(unittest.TestCase):
    def test_columns_present_no_nan_after_warmup(self):
        df = indicators.add_indicators(_frame(300))
        for col in ("ema50", "atr14", "vwap_day"):
            self.assertIn(col, df.columns)
            self.assertFalse(df[col].iloc[60:].isna().any(), col)

    def test_vwap_resets_daily(self):
        # Day 1 (bars 0-1, Mar 14 22:00-23:00): tp 100.
        # Day 2 (bars 2+, Mar 15 00:00): tp 200.
        df = _frame(50)
        df.loc[2:, ["o", "h", "l", "c"]] = [200.0, 201.0, 199.0, 200.0]
        df = indicators.add_indicators(df)
        # First bar of day 2: VWAP is that bar's own typical price.
        self.assertAlmostEqual(df.loc[2, "vwap_day"], 200.0)
        # Last bar of day 1: VWAP is 100 (only tp-100 bars so far).
        self.assertAlmostEqual(df.loc[1, "vwap_day"], 100.0)

    def test_atr_on_flat_bars_is_range(self):
        df = indicators.add_indicators(_frame(60))
        self.assertAlmostEqual(df.loc[59, "atr14"], 2.0)


class TestSignals(unittest.TestCase):
    def _setup_frame(self):
        df = _frame(80)
        df["ema50"] = 100.0
        df["vwap_day"] = 100.0
        return df

    def test_long_setup_touch_and_hold(self):
        # Close 101 > EMA 100 and > VWAP 100; low 99 <= VWAP 100.
        df = self._setup_frame()
        df.loc[70, ["o", "h", "l", "c"]] = [101.0, 102.0, 99.0, 101.0]
        df = signals.add_signals(df)
        self.assertTrue(df.loc[70, "long_setup"])
        self.assertFalse(df.loc[70, "short_setup"])

    def test_long_setup_rejected_when_close_below_vwap(self):
        # Touch (low 99) but close 99 < VWAP 100: the limit would
        # cross the market, so no setup.
        df = self._setup_frame()
        df.loc[70, ["o", "h", "l", "c"]] = [101.0, 102.0, 99.0, 99.0]
        df = signals.add_signals(df)
        self.assertFalse(df.loc[70, "long_setup"])

    def test_long_setup_rejected_when_no_touch(self):
        # Close above VWAP but low 100.5 never touched VWAP 100.
        df = self._setup_frame()
        df.loc[70, ["o", "h", "l", "c"]] = [101.0, 102.0, 100.5, 101.0]
        df = signals.add_signals(df)
        self.assertFalse(df.loc[70, "long_setup"])

    def test_short_setup_touch_and_hold(self):
        df = self._setup_frame()
        df.loc[70, ["o", "h", "l", "c"]] = [99.0, 101.0, 98.0, 99.0]
        df = signals.add_signals(df)
        self.assertTrue(df.loc[70, "short_setup"])
        self.assertFalse(df.loc[70, "long_setup"])

    def test_signals_boolean_no_nan(self):
        df = signals.add_signals(self._setup_frame())
        for col in ("long_setup", "short_setup"):
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())


class TestEngineFills(unittest.TestCase):
    def _fill_frame(self):
        """Long setup at bar 70 (limit 100); bar 71 dips to 99.5."""
        df = _engine_frame(120)
        df.loc[70, "long_setup"] = True
        df.loc[71, "l"] = 99.5  # trades through the 100 limit
        df.loc[71, "h"] = 101.0
        return df

    def test_trade_through_fill_at_limit(self):
        res = engine.run_engine(self._fill_frame())
        self.assertEqual(res["n_posted"], 1)
        self.assertEqual(res["n_filled"], 1)
        # The position fills at bar 71 and exits at max hold on bar
        # 95 (flat bars open at 100).
        self.assertEqual(len(res["trades"]), 1)
        tr = res["trades"].iloc[0]
        self.assertEqual(tr["side"], "long")
        self.assertAlmostEqual(tr["entry_px"], 100.0)
        self.assertEqual(tr["exit_reason"], "max_hold")
        self.assertAlmostEqual(tr["exit_px"], 100.0)  # flat bars open at 100

    def test_touch_without_trade_through_does_not_fill(self):
        df = self._fill_frame()
        df.loc[71, "l"] = 100.0  # touches exactly, never trades through
        df.loc[72:77, "l"] = 100.0
        res = engine.run_engine(df, fill_mode="trade_through")
        self.assertEqual(res["n_filled"], 0)
        self.assertEqual(res["n_expired"], 1)
        self.assertEqual(len(res["trades"]), 0)

    def test_touch_mode_fills_on_touch(self):
        df = self._fill_frame()
        df.loc[71, "l"] = 100.0
        res = engine.run_engine(df, fill_mode="touch")
        self.assertEqual(res["n_filled"], 1)

    def test_order_expires_after_six_bars(self):
        df = _engine_frame(120)
        df.loc[70, "long_setup"] = True
        # Bars 71..76 never trade through the 100 limit (low == 100);
        # bar 77 dips to 99, but the order expired at bar 77 already.
        df.loc[71:76, "l"] = 100.0
        df.loc[77, "l"] = 99.0
        res = engine.run_engine(df)
        self.assertEqual(res["n_posted"], 1)
        self.assertEqual(res["n_filled"], 0)
        self.assertEqual(res["n_expired"], 1)

    def test_unknown_fill_mode_rejected(self):
        with self.assertRaises(ValueError):
            engine.run_engine(self._fill_frame(), fill_mode="nope")


class TestEngineExits(unittest.TestCase):
    def _position_frame(self):
        """Long filled at 100 on bar 71 (ATR 2 -> target 104, stop 98)."""
        df = _engine_frame(120)
        df.loc[70, "long_setup"] = True
        df.loc[71, "l"] = 99.5
        return df

    def test_target_exit_at_limit(self):
        df = self._position_frame()
        df.loc[72, "h"] = 104.5  # trades through target 104
        df.loc[72, "l"] = 100.0
        res = engine.run_engine(df)
        tr = res["trades"].iloc[0]
        self.assertEqual(tr["exit_reason"], "target")
        self.assertAlmostEqual(tr["exit_px"], 104.0)
        self.assertAlmostEqual(tr["gross_pnl"], 400.0)  # (104-100) x 100 qty

    def test_stop_exit_at_limit(self):
        df = self._position_frame()
        df.loc[72, "l"] = 97.5  # trades through stop 98
        df.loc[72, "h"] = 101.0
        res = engine.run_engine(df)
        tr = res["trades"].iloc[0]
        self.assertEqual(tr["exit_reason"], "stop")
        self.assertAlmostEqual(tr["exit_px"], 98.0)
        self.assertAlmostEqual(tr["gross_pnl"], -200.0)

    def test_stop_wins_when_both_trade_through(self):
        df = self._position_frame()
        df.loc[72, "h"] = 105.0  # through target
        df.loc[72, "l"] = 97.0   # through stop
        res = engine.run_engine(df)
        tr = res["trades"].iloc[0]
        self.assertEqual(tr["exit_reason"], "stop")

    def test_target_touch_without_trade_through_does_not_exit(self):
        df = self._position_frame()
        df.loc[72, "h"] = 104.0  # touches target exactly
        df.loc[72, "l"] = 100.0
        # Position stays open; max hold exits at bar 95 open = 100.
        res = engine.run_engine(df)
        tr = res["trades"].iloc[0]
        self.assertEqual(tr["exit_reason"], "max_hold")

    def test_max_hold_exits_at_open_of_bar_24(self):
        df = self._position_frame()
        res = engine.run_engine(df)
        tr = res["trades"].iloc[0]
        self.assertEqual(tr["exit_reason"], "max_hold")
        self.assertEqual(tr["hold_bars"], 24)

    def test_no_new_order_while_position_open(self):
        df = self._position_frame()
        df.loc[72, "long_setup"] = True  # setup while in position
        res = engine.run_engine(df)
        self.assertEqual(res["n_posted"], 1)  # only the first order

    def test_short_side_mirror(self):
        df = _engine_frame(120)
        df.loc[70, "short_setup"] = True
        df.loc[71, "h"] = 100.5  # trades through the 100 limit
        df.loc[72, "l"] = 95.5  # trades through target 96
        df.loc[72, "h"] = 100.0
        res = engine.run_engine(df)
        self.assertEqual(res["n_filled"], 1)
        tr = res["trades"].iloc[0]
        self.assertEqual(tr["side"], "short")
        self.assertEqual(tr["exit_reason"], "target")
        self.assertAlmostEqual(tr["exit_px"], 96.0)
        self.assertAlmostEqual(tr["gross_pnl"], 400.0)


class TestEngineCosts(unittest.TestCase):
    def test_fees_match_cost_models(self):
        df = _engine_frame(120)
        df.loc[70, "long_setup"] = True
        df.loc[71, "l"] = 99.5
        df.loc[72, "h"] = 104.5
        res = engine.run_engine(df)
        tr = res["trades"].iloc[0]
        # qty = 10000/100 = 100; entry notional 10000, exit 10400.
        self.assertAlmostEqual(tr["entry_notional"], 10_000.0)
        self.assertAlmostEqual(tr["exit_notional"], 10_400.0)
        # haircut 0.00045/side x (10000+10400) = 9.18
        self.assertAlmostEqual(tr["fees_haircut_usd"], 9.18)
        # taker 0.00055/side x 20400 = 11.22
        self.assertAlmostEqual(tr["fees_taker_usd"], 11.22)
        # naive 0.00015/side x 20400 = 3.06
        self.assertAlmostEqual(tr["fees_naive_usd"], 3.06)
        self.assertAlmostEqual(tr["net_haircut_usd"], 400.0 - 9.18)

    def test_expectancy_bp_is_net_over_notional(self):
        df = _engine_frame(120)
        df.loc[70, "long_setup"] = True
        df.loc[71, "l"] = 99.5
        df.loc[72, "h"] = 104.5
        res = engine.run_engine(df)
        m = res["metrics"]["haircut"]
        # net $390.82 on $10,000 notional = 390.82bp per trade.
        self.assertAlmostEqual(m["expectancy_bp"], 390.82)
        self.assertAlmostEqual(m["expectancy_usd"], 390.82)

    def test_no_trades_metrics_are_zero(self):
        res = engine.run_engine(_engine_frame(120))
        self.assertEqual(res["metrics"]["haircut"]["trades"], 0)
        self.assertEqual(res["metrics"]["haircut"]["net_pnl_usd"], 0.0)
        self.assertEqual(res["n_posted"], 0)
        self.assertEqual(res["fill_rate"], 0.0)


class TestRisk(unittest.TestCase):
    def test_haircut_model_is_9bp_round_trip(self):
        fee, slip = risk.COST_MODELS["haircut"]
        self.assertAlmostEqual(2 * (fee + slip), 0.0009)

    def test_taker_model_is_11bp_round_trip(self):
        fee, slip = risk.COST_MODELS["taker"]
        self.assertAlmostEqual(2 * (fee + slip), 0.0011)

    def test_naive_model_is_3bp_round_trip(self):
        fee, slip = risk.COST_MODELS["naive"]
        self.assertAlmostEqual(2 * (fee + slip), 0.0003)

    def test_fixed_rule_constants(self):
        self.assertEqual(risk.NOTIONAL_USD, 10_000.0)
        self.assertEqual(risk.TARGET_ATR_MULT, 2.0)
        self.assertEqual(risk.STOP_ATR_MULT, 1.0)
        self.assertEqual(risk.MAX_HOLD_BARS, 24)
        self.assertEqual(risk.ORDER_VALID_BARS, 6)


if __name__ == "__main__":
    unittest.main()
