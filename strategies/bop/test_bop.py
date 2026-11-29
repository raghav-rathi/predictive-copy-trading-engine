"""Balance of Power (bop) tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.bop import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _crafted_df(bars):
    """bars: list of (o, h, l, c) tuples, hourly from T0."""
    t = (T0 + np.arange(len(bars)) * 3_600_000).astype("int64")
    arr = np.array(bars, dtype=float)
    return pd.DataFrame(
        {
            "t": t,
            "o": arr[:, 0],
            "h": arr[:, 1],
            "l": arr[:, 2],
            "c": arr[:, 3],
            "v": np.full(len(bars), 100.0),
        }
    )


def _const_raw_df(raw, n_bars=40):
    """Every bar has raw BOP == `raw` (+1 or -1): full-range bars."""
    if raw == 1:
        bars = [(100.0, 110.0, 100.0, 110.0)] * n_bars
    else:
        bars = [(110.0, 110.0, 100.0, 100.0)] * n_bars
    return _crafted_df(bars)


def _random_df(n_bars=300, seed=7):
    rng = np.random.default_rng(seed)
    c = 100.0 + rng.normal(0, 1.0, n_bars).cumsum()
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + rng.uniform(0.1, 1.0, n_bars)
    l = np.minimum(o, c) - rng.uniform(0.1, 1.0, n_bars)
    t = (T0 + np.arange(n_bars) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {"t": t, "o": o, "h": h, "l": l, "c": c, "v": np.full(n_bars, 100.0)}
    )


class TestBop(unittest.TestCase):
    def test_raw_bop_hand_checked(self):
        bars = [
            (100.0, 110.0, 100.0, 110.0),  # full-range up   -> +1
            (110.0, 110.0, 100.0, 100.0),  # full-range down -> -1
            (100.0, 100.0, 100.0, 100.0),  # zero-range       -> 0 (guard)
            (100.0, 110.0, 90.0, 105.0),   # (105-100)/20     -> +0.25
            (100.0, 110.0, 90.0, 100.0),   # doji mid-range   -> 0
            (100.0, 110.0, 90.0, 95.0),    # (95-100)/20      -> -0.25
        ]
        ind = indicators.add_indicators(_crafted_df(bars))
        expected = [1.0, -1.0, 0.0, 0.25, 0.0, -0.25]
        for i, e in enumerate(expected):
            self.assertAlmostEqual(float(ind["raw_bop"].iloc[i]), e, places=12)

    def test_zero_range_bar_gives_zero_not_nan(self):
        ind = indicators.add_indicators(_crafted_df([(100.0, 100.0, 100.0, 100.0)] * 20))
        self.assertTrue((ind["raw_bop"] == 0.0).all())
        self.assertFalse(ind["raw_bop"].isna().any())

    def test_ema_smoothing_constant_series(self):
        # Constant raw +1 -> EMA(14) is exactly +1 at every valid bar.
        ind = indicators.add_indicators(_const_raw_df(1))
        self.assertTrue(ind["bop"].iloc[:13].isna().all())
        self.assertTrue(np.allclose(ind["bop"].iloc[13:].to_numpy(), 1.0))
        ind = indicators.add_indicators(_const_raw_df(-1))
        self.assertTrue(np.allclose(ind["bop"].iloc[13:].to_numpy(), -1.0))

    def test_long_cross_fires_on_right_bar(self):
        # 20 bars raw -1, then raw +1. EMA(14) alpha = 2/15; after k
        # bars of +1 from -1, EMA = 1 - 2*(13/15)^k, which first
        # exceeds 0 at k = 5 -> bar 24.
        df = _crafted_df(
            [(110.0, 110.0, 100.0, 100.0)] * 20
            + [(100.0, 110.0, 100.0, 110.0)] * 20
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [24])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [24])
        self.assertFalse(bool(sig["short_entry"].any()))
        self.assertFalse(bool(sig["long_exit"].any()))
        # Hand-check the EMA values bracketing the cross.
        bop = sig["bop"]
        self.assertLess(float(bop.iloc[23]), 0.0)
        self.assertGreater(float(bop.iloc[24]), 0.0)
        self.assertAlmostEqual(float(bop.iloc[24]), 1 - 2 * (13 / 15) ** 5, places=10)

    def test_short_cross_fires_on_right_bar(self):
        # Mirror image: 20 bars raw +1, then raw -1 -> cross below 0 at bar 24.
        df = _crafted_df(
            [(100.0, 110.0, 100.0, 110.0)] * 20
            + [(110.0, 110.0, 100.0, 100.0)] * 20
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [24])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [24])
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_exit"].any()))

    def test_flip_both_ways(self):
        # -1 for 20 bars, +1 for 20, -1 for 20: long cross at 24,
        # short cross at 44 (EMA at bar 39 is ~0.886; after 5 bars
        # of -1 it first drops below 0).
        df = _crafted_df(
            [(110.0, 110.0, 100.0, 100.0)] * 20
            + [(100.0, 110.0, 100.0, 110.0)] * 20
            + [(110.0, 110.0, 100.0, 100.0)] * 20
        )
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [24])
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [44])
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [44])
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [24])

    def test_entries_mutually_exclusive_and_exits_mirror(self):
        sig = signals.add_signals(indicators.add_indicators(_random_df(2000)))
        self.assertFalse(bool((sig["long_entry"] & sig["short_entry"]).any()))
        self.assertFalse(bool((sig["long_exit"] & sig["short_exit"]).any()))
        # Exits are the opposite cross by construction.
        self.assertTrue((sig["long_exit"] == sig["short_entry"]).all())
        self.assertTrue((sig["short_exit"] == sig["long_entry"]).all())

    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_random_df(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        self.assertFalse(sig["bop"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_no_lookahead_truncation(self):
        full = _random_df(300)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (50, 150, 299):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("raw_bop", "bop", "atr14"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_random_df(5)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_registration_imports_cleanly(self):
        import strategies.bop as mod

        self.assertEqual(mod.SPEC.slug, "bop")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(mod.SPEC.source_name, "Balance of Power — Igor Livshin")
        self.assertEqual(
            mod.SPEC.source_url,
            "https://www.investopedia.com/terms/b/balanceofpower.asp",
        )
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
