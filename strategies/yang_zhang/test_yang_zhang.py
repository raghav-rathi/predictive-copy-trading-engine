"""Yang-Zhang volatility-expansion tests. Network-free, synthetic data only."""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.yang_zhang import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _df(o, c, h, l, t0=T0):
    n = len(o)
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


def _flat_df(n_bars=504, seed=1):
    """Near-flat closes; opens track closes (no overnight gaps)."""
    rng = np.random.default_rng(seed)
    c = 100.0 + rng.normal(0, 0.05, n_bars).cumsum()
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + 0.5
    l = np.minimum(o, c) - 0.5
    return _df(o, c, h, l)


# Hand-computed values for the crafted 3-bar series used below:
#   O=[100,101,102], C=[101,102,100], H=[102,103,103], L=[99,100,99]
# oc[i] = ln(C[i]/O[i])^2, rs[i] = ln(H/C)*ln(H/O) + ln(L/C)*ln(L/O).
# Overnight term is 0 on bars 1,2 (gapless: O[i] == C[i-1]) and NaN on bar 0.
OC_A = [9.900908408750885e-05, 9.70677452009798e-05, 0.0003921440478314035]
RS_A = [0.0003961147721684104, 0.00038834637063514294, 0.0005884131517204425]
# YZ var over bars 1..3 with vol_window=3 (bar 0's overnight term is
# NaN, so the first valid yz_var lands at bar 3, when the 3-bar
# window holds three valid overnight terms; the overnight mean is
# the mean of three zero terms). NOTE: k is evaluated at the
# passed window, so with vol_window=3, k = 0.34/(1.34+4/2) =
# 0.10179640718562875 (not the n=20 value 0.13904433921653034):
#   0 + k3*mean(OC_A[1:4]) + (1-k3)*mean(RS_A[1:4])
#   = 0.0004309997985821108
YZ_VAR_A = 0.0004309997985821108
YZ_VOL_A = 0.02076053464104696
# Fourth bar of the extended gapless series (O=100, C=101, H=102, L=99).
OC_A4 = 9.900908408750885e-05
RS_A4 = 0.0003961147721684104


class TestYangZhang(unittest.TestCase):
    def test_k_constant_hand_computed(self):
        # k = 0.34 / (1.34 + (n+1)/(n-1)) with n = 20:
        # 0.34 / (1.34 + 21/19) = 0.34 / 2.4452631578947367.
        self.assertAlmostEqual(indicators.YZ_K, 0.13904433921653034, places=12)
        self.assertAlmostEqual(indicators.yang_zhang_k(20), 0.13904433921653034, places=12)
        self.assertAlmostEqual(indicators.yang_zhang_k(10), 0.34 / (1.34 + 11 / 9), places=12)

    def test_variance_terms_hand_checked(self):
        ind = indicators.add_indicators(
            _df([100, 101, 102], [101, 102, 100], [102, 103, 103], [99, 100, 99]),
            vol_window=3,
            vol_sma=3,
        )
        # Bar 0 overnight term is NaN (no previous close exists).
        self.assertTrue(math.isnan(ind["yz_term_overnight"].iloc[0]))
        for i in (1, 2):
            self.assertAlmostEqual(ind["yz_term_overnight"].iloc[i], 0.0, places=12)
            self.assertAlmostEqual(ind["yz_term_oc"].iloc[i], OC_A[i], places=12)
            self.assertAlmostEqual(ind["yz_term_rs"].iloc[i], RS_A[i], places=12)
        self.assertAlmostEqual(ind["yz_term_oc"].iloc[0], OC_A[0], places=12)
        self.assertAlmostEqual(ind["yz_term_rs"].iloc[0], RS_A[0], places=12)

    def test_yz_vol_zero_overnight_matches_weighted_rs_oc(self):
        # Gapless series (overnight term zero): YZ var must reduce to
        # k*mean(oc) + (1-k)*mean(rs) -- the Rogers-Satchell /
        # open-to-close blend, with no overnight contribution.
        # Four bars: the first valid yz_var is at bar 3 (the
        # overnight term is NaN on bar 0, and the 3-bar rolling
        # mean needs three valid overnight terms).
        ind = indicators.add_indicators(
            _df([100, 101, 102, 100], [101, 102, 100, 101],
                [102, 103, 103, 102], [99, 100, 99, 99]),
            vol_window=3,
            vol_sma=3,
        )
        self.assertTrue(math.isnan(ind["yz_var"].iloc[2]))
        self.assertAlmostEqual(ind["yz_var"].iloc[3], YZ_VAR_A, places=12)
        self.assertAlmostEqual(ind["yz_vol"].iloc[3], YZ_VOL_A, places=12)
        k = indicators.yang_zhang_k(3)  # k follows the passed window
        weighted = (
            k * (OC_A[1] + OC_A[2] + OC_A4) / 3
            + (1 - k) * (RS_A[1] + RS_A[2] + RS_A4) / 3
        )
        self.assertAlmostEqual(ind["yz_var"].iloc[3], weighted, places=12)

    def test_yz_vol_full_formula_with_overnight_gaps(self):
        # Gapped series: O=[100,105,103,106], C=[101,104,106,105],
        # H=[102,106,107,107], L=[99,103,102,104]. Hand-computed YZ
        # var at bar 3 (vol_window=3, window bars 1..3):
        #   mean(ov[1:4]) + k3*mean(oc[1:4]) + (1-k3)*mean(rs[1:4])
        #   = 0.001004867522997067, vol = 0.031699645471157355
        #   (k3 = 0.34/(1.34+4/2) = 0.10179640718562875, since k
        #   follows the passed window).
        ind = indicators.add_indicators(
            _df([100, 105, 103, 106], [101, 104, 106, 105],
                [102, 106, 107, 107], [99, 103, 102, 104]),
            vol_window=3,
            vol_sma=3,
        )
        self.assertAlmostEqual(ind["yz_var"].iloc[3], 0.001004867522997067, places=12)
        self.assertAlmostEqual(ind["yz_vol"].iloc[3], 0.031699645471157355, places=12)
        # The overnight gaps must actually move the estimate: the
        # gapped vol is well above the gapless vol on the same closes.
        self.assertGreater(ind["yz_vol"].iloc[3], YZ_VOL_A)

    def test_overnight_term_uses_previous_close(self):
        # O[1]=105 vs C[0]=101: overnight term at bar 1 is ln(105/101)^2.
        ind = indicators.add_indicators(
            _df([100, 105, 103], [101, 104, 106], [102, 106, 107], [99, 103, 102]),
            vol_window=3,
            vol_sma=3,
        )
        self.assertAlmostEqual(
            ind["yz_term_overnight"].iloc[1], math.log(105 / 101) ** 2, places=12
        )
        self.assertAlmostEqual(
            ind["yz_term_overnight"].iloc[2], math.log(103 / 104) ** 2, places=12
        )

    def test_vol_is_sqrt_of_variance_and_nonnegative(self):
        ind = indicators.add_indicators(_flat_df(500), vol_window=20, vol_sma=60)
        valid = ind["yz_vol"].dropna()
        self.assertTrue((ind["yz_var"].dropna() >= 0).all())
        self.assertTrue((valid >= 0).all())
        self.assertTrue(
            np.allclose(valid**2, ind["yz_var"].loc[valid.index], rtol=1e-12)
        )
        # First valid yz_vol only after the 20-bar window fills.
        self.assertTrue(ind["yz_vol"].iloc[:20].isna().all())
        self.assertFalse(math.isnan(ind["yz_vol"].iloc[20]))

    def test_cross_above_fires_on_right_bars(self):
        # Fabricated indicator frame: vol crosses above its SMA at
        # bars 10 and 20 only; close above EMA20 at bar 10 (long),
        # below EMA20 at bar 20 (short).
        n = 30
        yz_vol = np.array([0.01] * 10 + [0.02] * 5 + [0.01] * 5 + [0.02] * 10)
        df = pd.DataFrame(
            {
                "yz_vol": yz_vol,
                "yz_vol_sma": np.full(n, 0.015),
                "c": np.array([100.0] * 10 + [101.0] * 5 + [99.0] * 5 + [99.0] * 10),
                "ema20": np.full(n, 100.0),
            }
        )
        sig = signals.add_signals(df)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [10])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [20])
        # Vol crosses back below at bar 15 -> exit fires for both sides.
        self.assertIn(15, sig.index[sig["long_exit"]].tolist())
        self.assertIn(15, sig.index[sig["short_exit"]].tolist())
        # No entry fires on a non-cross bar even though vol stays high.
        self.assertFalse(bool(sig["long_entry"].iloc[11]))
        self.assertFalse(bool(sig["short_entry"].iloc[21]))

    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat_df(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["yz_vol"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_no_lookahead_truncation(self):
        full = _flat_df(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (150, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("yz_var", "yz_vol", "yz_vol_sma", "ema20", "atr14"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_flat_df(5)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
        self.assertTrue(sig["yz_vol"].isna().all())

    def test_registration_imports_cleanly(self):
        import strategies.yang_zhang as mod

        self.assertEqual(mod.SPEC.slug, "yang_zhang")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 72)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs and risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 80)


if __name__ == "__main__":
    unittest.main()
