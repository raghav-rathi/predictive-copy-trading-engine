"""NR4 bracket-breakout tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.nr4 import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC


def _bars(specs):
    """Build an OHLC frame from (o, h, l, c) tuples."""
    n = len(specs)
    t = (T0 + np.arange(n) * 3_600_000).astype("int64")
    arr = np.array(specs, dtype=float)
    return pd.DataFrame(
        {
            "t": t,
            "o": arr[:, 0],
            "h": arr[:, 1],
            "l": arr[:, 2],
            "c": arr[:, 3],
            "v": np.full(n, 100.0),
        }
    )


def _series_a():
    """NR4 at bar 3 (range 5 < 10, 9, 8); bar 4 closes above the
    bracket high (long entry); bar 5 closes above it too but the
    bracket has expired."""
    return _bars(
        [
            (100, 105, 95, 100),      # range 10
            (100, 104.5, 95.5, 100),  # range 9
            (100, 104, 96, 100),      # range 8
            (100, 102.5, 97.5, 100),  # range 5 -> NR4, bracket [97.5, 102.5]
            (100, 104, 99, 103),      # range 5, close 103 > 102.5 -> LONG
            (103, 106, 100, 103.5),   # range 6, not NR4, bracket expired
        ]
    )


def _series_b():
    """NR4 at bar 3; bar 4 closes below the bracket low (short)."""
    return _bars(
        [
            (100, 105, 95, 100),
            (100, 104.5, 95.5, 100),
            (100, 104, 96, 100),
            (100, 102.5, 97.5, 100),  # NR4, bracket [97.5, 102.5]
            (100, 101, 96, 97),       # close 97 < 97.5 -> SHORT
            (97, 100, 94, 98),        # not NR4, inside, no entry
        ]
    )


def _series_c():
    """NR4 at bar 3; bar 4 closes INSIDE the bracket (setup expires);
    bar 5 closes above the old high but the bracket is gone."""
    return _bars(
        [
            (100, 105, 95, 100),
            (100, 104.5, 95.5, 100),
            (100, 104, 96, 100),
            (100, 102.5, 97.5, 100),  # NR4
            (100, 103, 97, 100),      # range 6, not NR4, close inside
            (100, 104, 98, 103),      # range 6, not NR4, bracket expired
        ]
    )


def _series_d():
    """NR4 at bars 3 AND 4 (consecutive re-arm); bar 5 closes above
    bar 4's bracket high -> long entry off the re-armed bracket."""
    return _bars(
        [
            (100, 105, 95, 100),
            (100, 104.5, 95.5, 100),
            (100, 104, 96, 100),
            (100, 102.5, 97.5, 100),  # NR4, bracket [97.5, 102.5]
            (100, 102, 98, 101),      # range 4 -> NR4, re-arm [98, 102]
            (101, 103.5, 98.5, 103),  # range 5, not NR4, close 103 > 102 -> LONG
        ]
    )


def _series_e():
    """Bar 3 range 5 is narrower than bars 0 and 2 but NOT bar 1
    (range 4) -> not an NR4."""
    return _bars(
        [
            (100, 105, 95, 100),    # range 10
            (100, 102, 98, 100),    # range 4
            (100, 104.5, 95.5, 100),  # range 9
            (100, 102.5, 97.5, 100),  # range 5, NOT < 4 -> not NR4
            (100, 104, 96, 103),    # close above 102.5, but no bracket
        ]
    )


def _walk_df(n_bars=2000, seed=7):
    """Random-walk synthetic frame for no-NaN / truncation tests."""
    rng = np.random.default_rng(seed)
    c = 100.0 + rng.normal(0, 1, n_bars).cumsum()
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + rng.uniform(0, 1.5, n_bars)
    l = np.minimum(o, c) - rng.uniform(0, 1.5, n_bars)
    t = (T0 + np.arange(n_bars) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {"t": t, "o": o, "h": h, "l": l, "c": c, "v": np.full(n_bars, 100.0)}
    )


class TestNR4(unittest.TestCase):
    def test_nr4_detection_positive(self):
        ind = indicators.add_indicators(_series_a())
        self.assertTrue(bool(ind["nr4"].iloc[3]))
        self.assertTrue(bool(ind["nr4"].iloc[3]))
        # Bar 0-2 cannot be NR4 (need 3 prior bars); bar 4's range
        # equals bar 3's, so it is not strictly narrower.
        self.assertFalse(bool(ind["nr4"].iloc[0]))
        self.assertFalse(bool(ind["nr4"].iloc[4]))
        self.assertFalse(bool(ind["nr4"].iloc[5]))

    def test_nr4_detection_not_narrower_than_all_three(self):
        ind = indicators.add_indicators(_series_e())
        # Range 5 beats 10 and 9 but not 4 -> not an NR4.
        self.assertFalse(bool(ind["nr4"].iloc[3]))
        self.assertFalse(bool(ind["nr4"].any()))

    def test_bracket_levels_equal_nr4_bar_high_low(self):
        ind = indicators.add_indicators(_series_a())
        self.assertEqual(float(ind["nr4_high"].iloc[3]), 102.5)
        self.assertEqual(float(ind["nr4_low"].iloc[3]), 97.5)
        self.assertEqual(float(ind["nr4_high"].iloc[4]), 102.5)
        self.assertEqual(float(ind["nr4_low"].iloc[4]), 97.5)

    def test_nr4_armed_window_is_next_bar_only(self):
        ind = indicators.add_indicators(_series_a())
        self.assertEqual(ind["nr4_armed"].tolist(), [False, False, False, True, True, False])

    def test_long_entry_next_bar_only(self):
        sig = signals.add_signals(indicators.add_indicators(_series_a()))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [4])
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_entry_on_nr4_bar_itself(self):
        sig = signals.add_signals(indicators.add_indicators(_series_a()))
        self.assertFalse(bool(sig["long_entry"].iloc[3]))
        self.assertFalse(bool(sig["short_entry"].iloc[3]))

    def test_short_entry_next_bar(self):
        sig = signals.add_signals(indicators.add_indicators(_series_b()))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [4])
        self.assertFalse(bool(sig["long_entry"].any()))

    def test_no_entry_when_next_bar_closes_inside(self):
        sig = signals.add_signals(indicators.add_indicators(_series_c()))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(bool(sig[col].any()), col)

    def test_no_entry_two_bars_later(self):
        sig = signals.add_signals(indicators.add_indicators(_series_a()))
        self.assertFalse(bool(sig["long_entry"].iloc[5]))
        sig_c = signals.add_signals(indicators.add_indicators(_series_c()))
        self.assertFalse(bool(sig_c["long_entry"].iloc[5]))

    def test_rearm_on_consecutive_nr4(self):
        ind = indicators.add_indicators(_series_d())
        self.assertTrue(bool(ind["nr4"].iloc[3]))
        self.assertTrue(bool(ind["nr4"].iloc[4]))
        # Bar 5's bracket is bar 4's (re-armed), not bar 3's.
        self.assertEqual(float(ind["nr4_high"].iloc[5]), 102.0)
        self.assertEqual(float(ind["nr4_low"].iloc[5]), 98.0)
        sig = signals.add_signals(ind)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [5])

    def test_no_bracket_no_entry(self):
        sig = signals.add_signals(indicators.add_indicators(_series_e()))
        for col in ("long_entry", "short_entry"):
            self.assertFalse(bool(sig[col].any()), col)

    def test_exits_mirror_opposite_entries(self):
        for series in (_series_a(), _series_b(), _series_c(), _series_d()):
            sig = signals.add_signals(indicators.add_indicators(series))
            pd.testing.assert_series_equal(
                sig["long_exit"], sig["short_entry"], check_names=False
            )
            pd.testing.assert_series_equal(
                sig["short_exit"], sig["long_entry"], check_names=False
            )

    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_walk_df()))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_no_lookahead_truncation(self):
        full = _walk_df(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (150, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("nr_range", "nr4", "nr4_high", "nr4_low", "nr4_armed", "atr14"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_series_a().iloc[:5]))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.nr4 as mod

        self.assertEqual(mod.SPEC.slug, "nr4")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 24)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs and risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 10)


if __name__ == "__main__":
    unittest.main()
