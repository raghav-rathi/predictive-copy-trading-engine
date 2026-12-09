"""Unit tests for cascade_filter_v2. No network access, no file reads.

Run from repo root:
    python3 -m unittest discover -s strategies/cascade_filter_v2 -t .
"""

import unittest

import numpy as np
import pandas as pd

from strategies.cascade_filter_v2 import indicators, markouts, risk, signals

T0 = 1773525600000  # 2026-03-14 22:00 UTC
HOUR = 3_600_000


def _frame(n_bars=80, price=100.0, volume=100.0):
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


def _signal_frame():
    """Flat frame with a down cascade at bar 40 and entries everywhere."""
    df = _frame(80)
    # Down cascade at bar 40: range 100, body 95, volume 300.
    df = _cascade_bar(df, 40, o=150.0, h=155.0, l=50.0, c=55.0, v=300.0)
    df = indicators.add_indicators(df)
    df["long_entry"] = False
    df["short_entry"] = False
    df["long_exit"] = False
    df["short_exit"] = False
    df.loc[38:47, "long_entry"] = True
    df.loc[38:47, "short_entry"] = True
    return df


class TestDirectionalColumns(unittest.TestCase):
    def test_down_cascade_blocks_longs_only(self):
        df = _signal_frame()
        # Down cascade at 40 -> long veto on signal bars 40..42 only.
        self.assertTrue(df.loc[40:42, "stand_aside_dir_long"].all())
        self.assertFalse(df.loc[43, "stand_aside_dir_long"])
        self.assertFalse(df.loc[39, "stand_aside_dir_long"])
        # Shorts are NOT vetoed by a down cascade.
        self.assertFalse(df.loc[40:42, "stand_aside_dir_short"].any())

    def test_up_cascade_blocks_shorts_only(self):
        df = _frame(80)
        df = _cascade_bar(df, 40, o=100.0, h=150.0, l=50.0, c=150.0, v=300.0)
        df = indicators.add_indicators(df)
        self.assertTrue(df.loc[40:42, "stand_aside_dir_short"].all())
        self.assertFalse(df.loc[43, "stand_aside_dir_short"])
        self.assertFalse(df.loc[40:42, "stand_aside_dir_long"].any())

    def test_no_cascade_no_veto(self):
        df = indicators.add_indicators(_frame(80))
        self.assertFalse(df["stand_aside_dir_long"].any())
        self.assertFalse(df["stand_aside_dir_short"].any())

    def test_columns_boolean_no_nan(self):
        df = indicators.add_indicators(_frame(80))
        for col in ("stand_aside_dir_long", "stand_aside_dir_short"):
            self.assertTrue(df[col].dtype == bool)
            self.assertFalse(df[col].isna().any())


class TestApplyOverlay(unittest.TestCase):
    def test_dir3_vetoes_only_against_direction(self):
        df = signals.apply_overlay(_signal_frame(), variant="dir3")
        # Down cascade at 40: longs vetoed 40..42, shorts untouched.
        self.assertFalse(df.loc[40:42, "long_entry"].any())
        self.assertTrue(df.loc[43, "long_entry"])
        self.assertTrue(df.loc[40:42, "short_entry"].all())
        self.assertTrue(df.loc[38:39, "long_entry"].all())

    def test_blanket6_vetoes_both_sides_six_bars(self):
        df = signals.apply_overlay(_signal_frame(), variant="blanket6")
        self.assertFalse(df.loc[40:45, "long_entry"].any())
        self.assertFalse(df.loc[40:45, "short_entry"].any())
        self.assertTrue(df.loc[46, "long_entry"])
        self.assertTrue(df.loc[46, "short_entry"])

    def test_none_passes_entries_through(self):
        df = signals.apply_overlay(_signal_frame(), variant="none")
        self.assertTrue(df.loc[38:47, "long_entry"].all())
        self.assertTrue(df.loc[38:47, "short_entry"].all())

    def test_exits_unchanged_in_all_variants(self):
        for variant in signals.VARIANTS:
            df = _signal_frame()
            df.loc[41, "long_exit"] = True
            df.loc[41, "short_exit"] = True
            out = signals.apply_overlay(df, variant=variant)
            self.assertTrue(out.loc[41, "long_exit"])
            self.assertTrue(out.loc[41, "short_exit"])

    def test_unknown_variant_rejected(self):
        with self.assertRaises(ValueError):
            signals.apply_overlay(_signal_frame(), variant="nope")

    def test_dir3_requires_directional_columns(self):
        df = _frame(20)
        df["long_entry"] = False
        df["short_entry"] = False
        df["long_exit"] = False
        df["short_exit"] = False
        with self.assertRaises(ValueError):
            signals.apply_overlay(df, variant="dir3")


class TestMarkouts(unittest.TestCase):
    def _markout_frame(self):
        # Long signal at bar 40, entry open at bar 41 = 100, close 6
        # bars later (bar 47) = 90 -> markout -1000bp (adverse).
        # Short signal at bar 50, entry open at bar 51 = 100, close
        # at bar 57 = 110 -> markout -1000bp (adverse).
        df = _frame(80)
        df.loc[41, "o"] = 100.0
        df.loc[47, "c"] = 90.0
        df.loc[51, "o"] = 100.0
        df.loc[57, "c"] = 110.0
        df = indicators.add_indicators(df)
        df["long_entry"] = False
        df["short_entry"] = False
        df["long_exit"] = False
        df["short_exit"] = False
        df.loc[40, "long_entry"] = True
        df.loc[50, "short_entry"] = True
        return df

    def test_markout_signs_and_magnitudes(self):
        rows = markouts.entry_markouts(self._markout_frame())
        self.assertEqual(len(rows), 2)
        long_row = rows[rows["side"] == "long"].iloc[0]
        short_row = rows[rows["side"] == "short"].iloc[0]
        self.assertAlmostEqual(long_row["markout_bp"], -1000.0)
        self.assertAlmostEqual(short_row["markout_bp"], -1000.0)

    def test_post_cascade_classification(self):
        # Down cascade at bar 40 makes the long signal at 40
        # post-cascade AND toxic; the short at 50 is neither.
        df = self._markout_frame()
        df = _cascade_bar(df, 40, o=150.0, h=155.0, l=50.0, c=55.0, v=300.0)
        df = indicators.add_indicators(df)
        df["long_entry"] = False
        df["short_entry"] = False
        df.loc[40, "long_entry"] = True
        df.loc[50, "short_entry"] = True
        rows = markouts.entry_markouts(df)
        long_row = rows[rows["side"] == "long"].iloc[0]
        short_row = rows[rows["side"] == "short"].iloc[0]
        self.assertTrue(long_row["post_cascade"])
        self.assertTrue(long_row["toxic"])
        self.assertFalse(long_row["aligned"])
        self.assertFalse(short_row["post_cascade"])
        self.assertFalse(short_row["toxic"])

    def test_aligned_classification(self):
        # Up cascade at bar 40: a long signal there is aligned
        # (cascade with the entry), not toxic.
        df = self._markout_frame()
        df = _cascade_bar(df, 40, o=100.0, h=150.0, l=50.0, c=150.0, v=300.0)
        df = indicators.add_indicators(df)
        df["long_entry"] = False
        df["short_entry"] = False
        df.loc[40, "long_entry"] = True
        df.loc[50, "short_entry"] = True
        rows = markouts.entry_markouts(df)
        long_row = rows[rows["side"] == "long"].iloc[0]
        self.assertTrue(long_row["post_cascade"])
        self.assertFalse(long_row["toxic"])
        self.assertTrue(long_row["aligned"])

    def test_signals_too_close_to_end_are_dropped(self):
        df = self._markout_frame()
        df.loc[78, "long_entry"] = True  # entry bar 79, exit bar 85 > 79
        rows = markouts.entry_markouts(df)
        self.assertEqual(len(rows), 2)

    def test_summarise_empty(self):
        df = indicators.add_indicators(_frame(80))
        df["long_entry"] = False
        df["short_entry"] = False
        s = markouts.summarise(markouts.entry_markouts(df))
        self.assertEqual(s["n_signals"], 0)
        self.assertTrue(np.isnan(s["mean_markout_bp_all"]))


class TestRisk(unittest.TestCase):
    def test_haircut_model_is_9bp_round_trip(self):
        # 0.015% fee + 0.03% haircut per side = 0.045%/side.
        self.assertAlmostEqual(risk.RISK_DOWE_HAIRCUT.fee_rate, 0.00015)
        self.assertAlmostEqual(risk.RISK_DOWE_HAIRCUT.slippage_rate, 0.00030)
        self.assertAlmostEqual(
            2 * (risk.RISK_DOWE_HAIRCUT.fee_rate + risk.RISK_DOWE_HAIRCUT.slippage_rate),
            0.0009,
        )

    def test_taker_model_is_11bp_round_trip(self):
        self.assertAlmostEqual(
            2 * (risk.RISK_DOWE_TAKER.fee_rate + risk.RISK_DOWE_TAKER.slippage_rate),
            0.0011,
        )

    def test_exits_and_sizing_unchanged_from_underlyings(self):
        from strategies.day_of_week_effect import risk as dowe_risk
        from strategies.hammer import risk as hammer_risk

        self.assertEqual(risk.RISK_DOWE_HAIRCUT.stop_atr_mult, dowe_risk.RISK.stop_atr_mult)
        self.assertEqual(risk.RISK_DOWE_HAIRCUT.max_hold_bars, dowe_risk.RISK.max_hold_bars)
        self.assertEqual(risk.RISK_HAMMER_HAIRCUT.trail_atr_mult, hammer_risk.RISK.trail_atr_mult)
        self.assertEqual(risk.RISK_HAMMER_HAIRCUT.max_hold_bars, hammer_risk.RISK.max_hold_bars)


class TestWiring(unittest.TestCase):
    def test_add_signals_all_variants(self):
        for variant in signals.VARIANTS:
            df = signals.add_signals(_frame(24 * 30), underlying="day_of_week_effect", variant=variant)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit",
                        "cascade", "stand_aside", "stand_aside_dir_long",
                        "stand_aside_dir_short"):
                self.assertIn(col, df.columns)
                self.assertFalse(df[col].isna().any(), f"{variant}:{col}")

    def test_add_signals_hammer_dir3(self):
        df = signals.add_signals(_frame(300), underlying="hammer", variant="dir3")
        self.assertIn("stand_aside_dir_long", df.columns)
        self.assertFalse(df["stand_aside_dir_long"].isna().any())

    def test_unknown_underlying_rejected(self):
        with self.assertRaises(ValueError):
            signals.add_signals(_frame(60), underlying="nope")


if __name__ == "__main__":
    unittest.main()
