"""PVO tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.pvo import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _make_df(volumes, price=100.0):
    """Flat-price OHLCV frame with the given volume series."""
    n = len(volumes)
    t = (T0 + np.arange(n) * 3_600_000).astype("int64")
    c = np.full(n, price)
    o = c.copy()
    h = c + 0.5
    l = c - 0.5
    return pd.DataFrame(
        {"t": t, "o": o, "h": h, "l": l, "c": c, "v": np.asarray(volumes, dtype=float)}
    )


def _hand_ema(values, n):
    """Recursive EMA, seeded at values[0], alpha = 2/(n+1).

    Mirrors pandas ewm(span=n, adjust=False) exactly (verified
    against pandas on a tiny series: span 3 over
    [100,110,120,130,140,150] gives
    [nan, nan, 112.5, 121.25, 130.625, 140.3125] with
    min_periods=3).
    """
    alpha = 2.0 / (n + 1)
    out = [float(values[0])]
    for x in values[1:]:
        out.append(alpha * float(x) + (1 - alpha) * out[-1])
    return out


def _hand_pvo(volumes):
    e12 = _hand_ema(volumes, 12)
    e26 = _hand_ema(volumes, 26)
    return [
        0.0 if e26[i] == 0 else (e12[i] - e26[i]) / e26[i] * 100.0
        for i in range(len(volumes))
    ]


def _hand_signal(pvo, first_valid=25, n=9):
    """EMA(9) of PVO seeded at the first valid PVO value."""
    alpha = 2.0 / (n + 1)
    sig = [np.nan] * len(pvo)
    prev = pvo[first_valid]
    sig[first_valid] = prev
    for i in range(first_valid + 1, len(pvo)):
        prev = alpha * pvo[i] + (1 - alpha) * prev
        sig[i] = prev
    return sig


# Volume step series: flat 100, jump to 300, drop to 50. PVO
# goes positive after the jump, negative after the drop.
STEP_VOL = [100.0] * 40 + [300.0] * 40 + [50.0] * 40


class TestPvoIndicators(unittest.TestCase):
    def test_pvo_formula_hand_computed_ema(self):
        vols = [100.0] * 26 + [200.0] * 26
        ind = indicators.add_indicators(_make_df(vols))
        e12 = _hand_ema(vols, 12)
        e26 = _hand_ema(vols, 26)
        for i in (25, 30, 40, 51):
            self.assertAlmostEqual(ind["ema12_vol"].iloc[i], e12[i], places=6)
            self.assertAlmostEqual(ind["ema26_vol"].iloc[i], e26[i], places=6)
            expect = (e12[i] - e26[i]) / e26[i] * 100.0
            self.assertAlmostEqual(ind["pvo"].iloc[i], expect, places=6)

    def test_pvo_nan_until_ema26_warms_up(self):
        ind = indicators.add_indicators(_make_df([100.0] * 60))
        self.assertTrue(ind["pvo"].iloc[:25].isna().all())
        self.assertFalse(ind["pvo"].iloc[25:].isna().any())

    def test_signal_line_hand_computed(self):
        ind = indicators.add_indicators(_make_df(STEP_VOL))
        pvo = _hand_pvo(STEP_VOL)
        sig = _hand_signal(pvo)
        # Signal line is NaN until 9 valid PVO values exist
        # (first valid PVO at bar 25 -> first signal at bar 33).
        self.assertTrue(ind["pvo_signal"].iloc[:33].isna().all())
        for i in (33, 40, 60, 80, 119):
            self.assertAlmostEqual(ind["pvo_signal"].iloc[i], sig[i], places=6)

    def test_signal_line_not_all_nan(self):
        # Regression: a naive ema(pvo, 9) over the NaN-prefixed PVO
        # series stays NaN forever (pandas adjust=False ewm
        # propagates the NaN seed), which would kill every
        # signal-line exit. The shipped implementation must not.
        ind = indicators.add_indicators(_make_df(STEP_VOL))
        self.assertFalse(ind["pvo_signal"].iloc[40:].isna().any())

    def test_zero_volume_guard(self):
        ind = indicators.add_indicators(_make_df([0.0] * 60))
        # PVO is NaN while EMA26 warms up, then 0.0 (not NaN, not
        # inf) wherever EMA26 == 0 -- the division-by-zero guard.
        self.assertTrue(ind["pvo"].iloc[:25].isna().all())
        self.assertTrue((ind["pvo"].iloc[25:] == 0.0).all())
        self.assertFalse(ind["pvo"].iloc[25:].isna().any())
        sig = signals.add_signals(ind)
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(bool(sig[col].any()), col)


class TestPvoSignals(unittest.TestCase):
    def _sig(self, vols=STEP_VOL, **kw):
        return signals.add_signals(indicators.add_indicators(_make_df(vols)), **kw)

    def test_cross_above_fires_on_right_bars(self):
        sig = self._sig()
        pvo = _hand_pvo(STEP_VOL)
        expect = [
            i for i in range(26, len(pvo))
            if pvo[i - 1] <= 0 < pvo[i]
        ]
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), expect)
        self.assertTrue(len(expect) >= 1)

    def test_cross_below_fires_on_right_bars(self):
        sig = self._sig()
        pvo = _hand_pvo(STEP_VOL)
        expect = [
            i for i in range(26, len(pvo))
            if pvo[i - 1] >= 0 > pvo[i]
        ]
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), expect)
        self.assertTrue(len(expect) >= 1)

    def test_exits_use_signal_line(self):
        sig = self._sig()
        pvo = _hand_pvo(STEP_VOL)
        line = _hand_signal(pvo)
        # A long exit needs the previous bar's signal defined:
        # first valid signal at 33, so crosses from bar 34 on.
        expect_long_exit = [
            i for i in range(34, len(pvo))
            if pvo[i - 1] >= line[i - 1] and pvo[i] < line[i]
        ]
        expect_short_exit = [
            i for i in range(34, len(pvo))
            if pvo[i - 1] <= line[i - 1] and pvo[i] > line[i]
        ]
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), expect_long_exit)
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), expect_short_exit)
        self.assertTrue(len(expect_long_exit) >= 1)

    def test_no_nan_and_boolean_signals(self):
        sig = self._sig()
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_entries_never_both_sides_same_bar(self):
        sig = self._sig()
        self.assertFalse(bool((sig["long_entry"] & sig["short_entry"]).any()))

    def test_signal_entry_variant_uses_signal_line(self):
        sig = self._sig(entry_mode="signal")
        pvo = _hand_pvo(STEP_VOL)
        line = _hand_signal(pvo)
        expect_long = [
            i for i in range(34, len(pvo))
            if pvo[i - 1] <= line[i - 1] and pvo[i] > line[i]
        ]
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), expect_long)
        # Exits are unchanged by the entry variant.
        shipped = self._sig()
        self.assertEqual(
            sig.index[sig["long_exit"]].tolist(),
            shipped.index[shipped["long_exit"]].tolist(),
        )

    def test_bad_entry_mode_raises(self):
        with self.assertRaises(ValueError):
            self._sig(entry_mode="bogus")

    def test_no_lookahead_truncation(self):
        full = _make_df(STEP_VOL)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (40, 80, 119):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("ema12_vol", "ema26_vol", "pvo", "pvo_signal", "atr14"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_make_df([100.0] * 5)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)


class TestPvoRegistration(unittest.TestCase):
    def test_registration_imports_cleanly(self):
        import strategies.pvo as mod

        self.assertEqual(mod.SPEC.slug, "pvo")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(mod.SPEC.source_url,
                         "https://www.investopedia.com/terms/p/percentage-volume-oscillator-pvo.asp")
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 48)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs and risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 30)


if __name__ == "__main__":
    unittest.main()
