"""Double top tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.double_top import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _mk(o, h, l, c, t0=T0):
    n = len(c)
    t = (t0 + np.arange(n) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {
            "t": t,
            "o": np.asarray(o, dtype=float),
            "h": np.asarray(h, dtype=float),
            "l": np.asarray(l, dtype=float),
            "c": np.asarray(c, dtype=float),
            "v": np.full(n, 100.0),
        }
    )


def _flat(n_bars=70, c=105.0):
    """Flat bars: h=110, l=100, c=105 -- ATR 10, no pivots."""
    return _mk([c] * n_bars, [110.0] * n_bars, [100.0] * n_bars, [c] * n_bars)


def _seg_to_df(base, seg):
    """Append (o, h, l, c) tuples to ``base`` with contiguous
    hourly timestamps."""
    n0 = len(base)
    t0 = T0 + n0 * 3_600_000
    o, h, l, c = zip(*seg)
    return pd.concat([base, _mk(o, h, l, c, t0=t0)], ignore_index=True)


# Canonical double top, bars 60-80 on a flat base (c=100):
#   top 1 at bar 60 (h=120), pullback trough low 92 at bar
#   65, top 2 at bar 70 (h=119, rejection candle),
#   neckline 92, target 92-(120-92)=64, top2 119.
#   Pivot 2 confirms on bar 75; the close crosses below
#   the neckline on bar 80 -> short_entry at 80.
SEG = [
    (110.0, 120.0, 108.0, 112.0),  # 60 top 1
    (108.0, 113.0, 106.0, 108.0),  # 61
    (104.0, 110.0, 102.0, 104.0),  # 62
    (100.0, 107.0, 98.0, 100.0),   # 63
    (97.0, 104.0, 95.0, 97.0),     # 64
    (95.0, 101.0, 92.0, 95.0),     # 65 trough
    (96.0, 98.0, 94.0, 96.0),      # 66
    (100.0, 102.0, 98.0, 100.0),   # 67
    (106.0, 108.0, 104.0, 106.0),  # 68
    (110.0, 112.0, 108.0, 110.0),  # 69
    (114.0, 119.0, 110.0, 110.0),  # 70 top 2 (rejection)
    (108.0, 114.0, 106.0, 108.0),  # 71
    (106.0, 111.0, 104.0, 106.0),  # 72
    (104.0, 108.0, 102.0, 104.0),  # 73
    (102.0, 105.0, 100.0, 102.0),  # 74
    (100.0, 102.0, 98.0, 100.0),   # 75 pivot 2 confirms
    (96.0, 98.0, 95.0, 96.0),      # 76
    (95.0, 97.0, 94.0, 95.0),      # 77
    (94.0, 96.0, 93.0, 94.0),      # 78
    (93.0, 95.0, 92.0, 93.0),      # 79
    (91.0, 94.0, 90.0, 91.0),      # 80 neckline break
]


def _canonical():
    return _seg_to_df(_flat(60, c=100.0), SEG)


def _armed():
    """Canonical series through bar 75 (pivot 2 confirmed,
    pattern armed, neckline not yet broken). Extension bars
    start at 76."""
    return _seg_to_df(_flat(60, c=100.0), SEG[:16])


class TestDoubleTopIndicators(unittest.TestCase):
    def test_atr14_hand_checked_flat(self):
        ind = indicators.add_indicators(_flat(70))
        self.assertAlmostEqual(ind["atr14"].iloc[13], 10.0)
        self.assertAlmostEqual(ind["atr14"].iloc[69], 10.0)


class TestDoubleTopSignals(unittest.TestCase):
    def test_double_top_short_on_neckline_break(self):
        sig = signals.add_signals(indicators.add_indicators(_canonical()))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [80])
        self.assertFalse(bool(sig["long_entry"].any()))
        # Target = neckline - pattern height = 92 - 28 = 64;
        # invalidation level = second top 119.
        self.assertAlmostEqual(sig["double_top_target"].iloc[80], 64.0)
        self.assertAlmostEqual(sig["double_top_top"].iloc[80], 119.0)

    def test_tops_too_far_apart_fails(self):
        # Second top at 117: |117-120| = 3 > 2% of 120 (2.4).
        # Still a pivot (117 > neighbours) and still a
        # rejection candle, so only the tolerance fails it.
        seg = list(SEG)
        seg[10] = (113.0, 117.0, 110.0, 110.0)
        sig = signals.add_signals(
            indicators.add_indicators(_seg_to_df(_flat(60, c=100.0), seg))
        )
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_shallow_trough_fails(self):
        # Pullback only to a 110 low: height 10 < 1.5 x ATR.
        seg = list(SEG)
        seg[0] = (110.0, 120.0, 112.0, 112.0)
        seg[1] = (112.0, 114.0, 112.0, 113.0)
        seg[2] = (112.5, 113.0, 112.0, 112.5)
        seg[3] = (112.0, 113.0, 112.0, 112.0)
        seg[4] = (112.0, 113.0, 112.0, 112.0)
        seg[5] = (112.0, 113.0, 112.0, 112.0)
        seg[6] = (112.0, 114.0, 112.0, 112.0)
        seg[7] = (112.5, 114.0, 112.0, 112.5)
        seg[8] = (113.0, 115.0, 112.0, 113.0)
        seg[9] = (114.0, 116.0, 113.0, 114.0)
        sig = signals.add_signals(
            indicators.add_indicators(_seg_to_df(_flat(60, c=100.0), seg))
        )
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_rejection_at_second_top_fails(self):
        # Second top prints as a strong white candle (close
        # near the high, tiny upper shadow): no rejection.
        seg = list(SEG)
        seg[10] = (110.0, 119.0, 110.0, 118.0)
        sig = signals.add_signals(
            indicators.add_indicators(_seg_to_df(_flat(60, c=100.0), seg))
        )
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_neckline_not_broken_no_entry(self):
        df = _seg_to_df(
            _armed(),
            [
                (96.0, 98.0, 95.0, 96.0),
                (97.0, 99.0, 96.0, 97.0),
                (98.0, 100.0, 97.0, 98.0),
                (99.0, 101.0, 98.0, 99.0),
                (100.0, 102.0, 99.0, 100.0),
            ],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_close_above_second_top_disarms(self):
        # Bar 76 closes at 120, above the second top (119):
        # the armed pattern is discarded, so the later
        # neckline break (bar 81) does not fire.
        df = _seg_to_df(
            _armed(),
            [
                (118.0, 121.0, 117.0, 120.0),  # 76
                (95.0, 96.0, 94.0, 95.0),     # 77
                (94.0, 95.0, 93.0, 94.0),     # 78
                (93.0, 94.0, 92.0, 93.0),     # 79
                (92.0, 93.0, 91.0, 92.0),     # 80
                (91.0, 92.0, 90.0, 91.0),     # 81
            ],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_short_exit_on_target(self):
        df = _seg_to_df(
            _canonical(),
            [
                (80.0, 82.0, 79.0, 80.0),  # 81
                (70.0, 72.0, 69.0, 70.0),  # 82
                (63.0, 65.0, 62.0, 63.0),  # 83 crosses below 64
            ],
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [80])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [83])

    def test_short_exit_on_close_above_top(self):
        df = _seg_to_df(
            _canonical(),
            [(118.0, 121.0, 117.0, 120.0)],  # 81 closes above 119
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [80])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [81])

    def test_longs_all_false(self):
        sig = signals.add_signals(indicators.add_indicators(_canonical()))
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["long_exit"].any()))


class TestDoubleTopHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        # Flat series: no pivots at all, so no entries.
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_no_lookahead_truncation(self):
        full = _flat(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (100, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            av, bv = ind_full["atr14"].iloc[j], ind_tr["atr14"].iloc[j]
            self.assertTrue((pd.isna(av) and pd.isna(bv)) or av == bv, j)
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_no_lookahead_truncation_on_pattern(self):
        # The canonical pattern truncated at each bar must
        # give the same entry decision at that bar as the
        # full series (the pivot lag is enforced, not just
        # the indicator values).
        full = _canonical()
        sig_full = signals.add_signals(indicators.add_indicators(full))
        for j in (70, 75, 79, 80):
            sig_tr = signals.add_signals(
                indicators.add_indicators(full.iloc[: j + 1])
            )
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(
                    bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j)
                )

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(5)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)

    def test_nan_bars_no_crash(self):
        df = _flat(70)
        df.loc[40, "c"] = np.nan
        sig = signals.add_signals(indicators.add_indicators(df))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.double_top as mod

        self.assertEqual(mod.SPEC.slug, "double_top")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 120)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertFalse(risk.RISK.allow_longs)
        self.assertTrue(risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 60)


if __name__ == "__main__":
    unittest.main()
