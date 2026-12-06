"""Unit tests for cascade_standaside. No network access.

Run from repo root:
    python3 -m unittest discover -s strategies/cascade_standaside -t .
"""

import unittest

import numpy as np
import pandas as pd

from strategies.cascade_standaside import indicators, risk, signals

T0 = 1773525600000  # 2026-03-14 22:00 UTC
HOUR = 3_600_000


def _frame(n_bars=60, price=100.0, volume=100.0):
    """Flat 1h bars: range 10, zero body, constant volume."""
    t = np.arange(n_bars) * HOUR + T0
    return pd.DataFrame(
        {
            "t": t,
            "o": np.full(n_bars, price),
            "h": np.full(n_bars, price + 5.0),
            "l": np.full(n_bars, price - 5.0),
            "c": np.full(n_bars, price),
            "v": np.full(n_bars, volume),
        }
    )


def _cascade_bar(df, i, o, h, l, c, v):
    df.loc[i, ["o", "h", "l", "c", "v"]] = [o, h, l, c, v]
    return df


class TestCascadeDetection(unittest.TestCase):
    def test_flat_bars_are_not_cascades(self):
        df = indicators.add_indicators(_frame(60))
        self.assertFalse(df["cascade"].any())
        self.assertTrue((df["cascade_dir"] == 0).all())
        self.assertFalse(df["stand_aside"].any())

    def test_full_cascade_bar_detected(self):
        # ATR(14) on flat bars converges to the 10-point range.
        df = _frame(60)
        # Up cascade at bar 40: range 100, body 50, volume 300.
        df = _cascade_bar(df, 40, o=100.0, h=150.0, l=50.0, c=150.0, v=300.0)
        df = indicators.add_indicators(df)
        self.assertTrue(df.loc[40, "cascade"])
        self.assertEqual(df.loc[40, "cascade_dir"], 1)

    def test_down_cascade_direction(self):
        df = _frame(60)
        df = _cascade_bar(df, 40, o=150.0, h=155.0, l=50.0, c=55.0, v=300.0)
        df = indicators.add_indicators(df)
        self.assertTrue(df.loc[40, "cascade"])
        self.assertEqual(df.loc[40, "cascade_dir"], -1)

    def test_range_without_volume_is_not_a_cascade(self):
        # Meets the range and body tests but volume is only 1.5x the
        # trailing median (needs > 2x) -> NOT a cascade.
        df = _frame(60)
        df = _cascade_bar(df, 40, o=100.0, h=150.0, l=50.0, c=150.0, v=150.0)
        df = indicators.add_indicators(df)
        self.assertFalse(df.loc[40, "cascade"])
        self.assertEqual(df.loc[40, "cascade_dir"], 0)

    def test_range_without_body_is_not_a_cascade(self):
        # Range 100 and volume 300, but a 5-point body (< 1.5x ATR)
        # -> NOT a cascade.
        df = _frame(60)
        df = _cascade_bar(df, 40, o=100.0, h=150.0, l=50.0, c=105.0, v=300.0)
        df = indicators.add_indicators(df)
        self.assertFalse(df.loc[40, "cascade"])

    def test_volume_without_range_is_not_a_cascade(self):
        # Volume 300 but a normal 10-point range -> NOT a cascade.
        df = _frame(60)
        df = _cascade_bar(df, 40, o=100.0, h=105.0, l=95.0, c=100.0, v=300.0)
        df = indicators.add_indicators(df)
        self.assertFalse(df.loc[40, "cascade"])

    def test_columns_are_boolean_no_nan(self):
        df = indicators.add_indicators(_frame(60))
        for col in ("cascade", "stand_aside"):
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())
        self.assertFalse(df["cascade_dir"].isna().any())


class TestStandAsideWindow(unittest.TestCase):
    def _overlay_frame(self):
        df = _frame(60)
        df = _cascade_bar(df, 40, o=100.0, h=150.0, l=50.0, c=150.0, v=300.0)
        df = indicators.add_indicators(df)
        # Hand-set entries on every bar after the cascade.
        df["long_entry"] = False
        df["short_entry"] = False
        df["long_exit"] = False
        df["short_exit"] = False
        df.loc[40:47, "long_entry"] = True
        df.loc[40:47, "short_entry"] = True
        df.loc[43, "long_exit"] = True  # an exit inside the window
        return df

    def test_suppresses_exactly_six_bars(self):
        df = signals.apply_overlay(self._overlay_frame())
        # Cascade on bar 40 -> signals on bars 40..45 suppressed
        # (executions on bars 41..46, the 6 bars after the cascade);
        # bar 46 is free again.
        self.assertFalse(df.loc[40:45, "long_entry"].any())
        self.assertFalse(df.loc[40:45, "short_entry"].any())
        self.assertTrue(df.loc[46, "long_entry"])
        self.assertTrue(df.loc[46, "short_entry"])
        self.assertTrue(df.loc[47, "long_entry"])

    def test_cascade_bar_itself_suppressed(self):
        # The signal generated ON the cascade bar executes at the
        # next bar's open — inside the stand-aside window — so the
        # cascade bar's own entry signal is vetoed too.
        df = signals.apply_overlay(self._overlay_frame())
        self.assertFalse(df.loc[40, "long_entry"])

    def test_exits_unchanged_inside_window(self):
        df = signals.apply_overlay(self._overlay_frame())
        self.assertTrue(df.loc[43, "long_exit"])

    def test_stand_aside_column_matches_window(self):
        df = indicators.add_indicators(
            _cascade_bar(_frame(60), 40, o=100.0, h=150.0, l=50.0, c=150.0, v=300.0)
        )
        self.assertTrue(df.loc[40:45, "stand_aside"].all())
        self.assertFalse(df.loc[46, "stand_aside"])
        self.assertFalse(df.loc[39, "stand_aside"])

    def test_apply_overlay_requires_stand_aside_column(self):
        df = _frame(20)
        df["long_entry"] = False
        df["short_entry"] = False
        df["long_exit"] = False
        df["short_exit"] = False
        with self.assertRaises(ValueError):
            signals.apply_overlay(df)


class TestWiring(unittest.TestCase):
    def test_add_signals_dowe_columns(self):
        # 30 days of hourly bars so the weekly legs fire.
        df = signals.add_signals(_frame(24 * 30), underlying="day_of_week_effect")
        for col in ("long_entry", "short_entry", "long_exit", "short_exit",
                    "cascade", "stand_aside"):
            self.assertIn(col, df.columns)
            self.assertFalse(df[col].isna().any(), col)
        # Indicator columns exist; NaN only inside the warmup window.
        self.assertIn("atr14", df.columns)
        self.assertFalse(df["atr14"].iloc[30:].isna().any())
        # Flat prices: no cascades, so entries equal the raw legs.
        self.assertFalse(df["cascade"].any())
        self.assertEqual(int(df["long_entry"].sum()), 5)  # 5 Sundays in the 30-day frame

    def test_add_signals_hammer_columns(self):
        df = signals.add_signals(_frame(300), underlying="hammer")
        for col in ("long_entry", "short_entry", "long_exit", "short_exit",
                    "cascade", "stand_aside"):
            self.assertIn(col, df.columns)
            self.assertFalse(df[col].isna().any(), col)
        self.assertIn("ema50", df.columns)
        self.assertFalse(df["ema50"].iloc[60:].isna().any())

    def test_unknown_underlying_rejected(self):
        with self.assertRaises(ValueError):
            signals.add_signals(_frame(60), underlying="nope")

    def test_overlay_only_removes_entries(self):
        # With a cascade injected on a Sunday 23:00 bar, the Monday
        # long leg (signalled that bar) must be vetoed; exits intact.
        df = _frame(24 * 30)
        df = indicators.add_indicators(df)
        # Find a Sunday 23:00 bar: 2026-03-14 is a Saturday; bar 25 is
        # Sunday 2026-03-15 23:00 UTC.
        ts = pd.to_datetime(df["t"], unit="ms", utc=True)
        sun23 = (ts.dt.weekday == 6) & (ts.dt.hour == 23)
        i = int(np.where(sun23.to_numpy())[0][0])
        df = _cascade_bar(df, i, o=100.0, h=150.0, l=50.0, c=150.0, v=300.0)
        raw = signals.add_signals(df.copy(), underlying="day_of_week_effect")
        # Rebuild the no-overlay baseline from the same frame.
        from strategies.day_of_week_effect import indicators as dowe_ind
        from strategies.day_of_week_effect import signals as dowe_sig

        base = dowe_sig.add_signals(dowe_ind.add_indicators(df.copy()))
        self.assertTrue(base.loc[i, "long_entry"])
        self.assertFalse(raw.loc[i, "long_entry"])  # vetoed by stand-aside
        self.assertTrue((raw["long_exit"] == base["long_exit"]).all())
        self.assertTrue((raw["short_exit"] == base["short_exit"]).all())


class TestContinuationRate(unittest.TestCase):
    def test_continuation_counts_direction(self):
        df = _frame(80)
        # Down cascade at 40, close 6 bars later lower -> continued.
        df = _cascade_bar(df, 40, o=150.0, h=155.0, l=50.0, c=55.0, v=300.0)
        df.loc[41:46, "c"] = 50.0
        df.loc[41:46, "o"] = 50.0
        df.loc[41:46, "h"] = 55.0
        df.loc[41:46, "l"] = 45.0
        # Up cascade at 60, close 6 bars later lower -> NOT continued.
        df = _cascade_bar(df, 60, o=50.0, h=150.0, l=45.0, c=145.0, v=300.0)
        df.loc[61:66, "c"] = 140.0
        df.loc[61:66, "o"] = 140.0
        df.loc[61:66, "h"] = 145.0
        df.loc[61:66, "l"] = 135.0
        df = indicators.add_indicators(df)
        cont = indicators.continuation_rate(df)
        self.assertEqual(cont["n_cascade"], 2)
        self.assertEqual(cont["n_continued"], 1)
        self.assertAlmostEqual(cont["rate"], 0.5)

    def test_no_cascades_returns_nan(self):
        df = indicators.add_indicators(_frame(60))
        cont = indicators.continuation_rate(df)
        self.assertEqual(cont["n_cascade"], 0)
        self.assertTrue(np.isnan(cont["rate"]))


class TestRiskReuse(unittest.TestCase):
    def test_risk_configs_are_the_underlyings(self):
        from strategies.day_of_week_effect import risk as dowe_risk
        from strategies.hammer import risk as hammer_risk

        self.assertIs(risk.RISK_DOWE, dowe_risk.RISK)
        self.assertIs(risk.RISK_HAMMER, hammer_risk.RISK)
        self.assertEqual(risk.RISK_DOWE.fee_rate, 0.00045)
        self.assertEqual(risk.RISK_DOWE.slippage_rate, 0.0001)
        self.assertEqual(risk.RISK_HAMMER.max_hold_bars, 120)
        self.assertEqual(risk.RISK_DOWE.max_hold_bars, 30)


if __name__ == "__main__":
    unittest.main()
