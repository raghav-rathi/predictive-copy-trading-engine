"""Three Black Crows tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.three_black_crows import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _df(bars):
    """bars: list of (o, h, l, c) tuples, hourly from T0."""
    n = len(bars)
    arr = np.array(bars, dtype=float)
    t = (T0 + np.arange(n) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {"t": t, "o": arr[:, 0], "h": arr[:, 1], "l": arr[:, 2],
         "c": arr[:, 3], "v": np.full(n, 100.0)}
    )


def _crows_df():
    """Flat bar, then a textbook Three Black Crows at bars 1-3,
    a further down bar (4), then a bullish bar (5)."""
    return _df([
        (100.0, 100.5, 99.5, 100.0),   # 0: flat
        (100.0, 100.5, 96.5, 97.0),   # 1: crow 1 (body 75%, close bottom 12.5%)
        (98.5, 99.0, 95.0, 95.5),     # 2: crow 2 (opens inside bar 1 body)
        (97.0, 97.5, 93.5, 94.0),     # 3: crow 3 (opens inside bar 2 body)
        (94.0, 94.5, 92.5, 93.0),     # 4: down, not a crow (body 50%)
        (93.0, 94.0, 92.5, 93.8),     # 5: bullish close
    ])


def _flat_df(n_bars=504, seed=1):
    rng = np.random.default_rng(seed)
    c = np.full(n_bars, 100.0) + rng.normal(0, 0.01, n_bars).cumsum() * 0
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + 0.5
    l = np.minimum(o, c) - 0.5
    t = (T0 + np.arange(n_bars) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {"t": t, "o": o, "h": h, "l": l, "c": c, "v": np.full(n_bars, 100.0)}
    )


def _sig(df, **kw):
    return signals.add_signals(indicators.add_indicators(df), **kw)


class TestThreeBlackCrows(unittest.TestCase):
    def test_crafted_crows_fires_on_third_bar(self):
        sig = _sig(_crows_df())
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [3])
        ind = indicators.add_indicators(_crows_df())
        self.assertTrue(bool(ind["three_black_crows"].iloc[3]))
        self.assertFalse(bool(ind["three_black_crows"].iloc[2]))
        self.assertTrue(bool(ind["long_bodied_down"].iloc[1]))
        self.assertTrue(bool(ind["long_bodied_down"].iloc[2]))
        self.assertTrue(bool(ind["long_bodied_down"].iloc[3]))

    def test_second_candle_opens_outside_prior_body_no_fire(self):
        df = _df([
            (100.0, 100.5, 99.5, 100.0),
            (101.0, 101.5, 97.5, 98.0),   # crow 1
            (102.0, 102.5, 95.5, 96.0),  # opens ABOVE bar 1 body [98, 101]
            (97.0, 97.5, 92.5, 93.0),    # crow 3
        ])
        sig = _sig(df)
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_small_bodied_middle_candle_no_fire(self):
        df = _df([
            (100.0, 100.5, 99.5, 100.0),
            (100.0, 100.5, 96.5, 97.0),   # crow 1
            (97.5, 98.0, 96.5, 96.8),     # body 0.7 / range 1.5 = 47% < 60%
            (97.0, 97.5, 93.5, 94.0),     # crow 3
        ])
        sig = _sig(df)
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_closes_not_strictly_descending_no_fire(self):
        df = _df([
            (100.0, 100.5, 99.5, 100.0),
            (100.0, 100.5, 96.5, 97.0),   # crow 1
            (98.5, 99.0, 95.0, 95.5),     # crow 2
            (98.0, 98.5, 95.75, 96.0),    # long-bodied, but close 96 > 95.5
        ])
        sig = _sig(df)
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_close_not_in_bottom_quarter_no_fire(self):
        df = _df([
            (100.0, 100.5, 99.5, 100.0),
            (100.0, 100.5, 96.5, 97.0),   # crow 1
            (98.5, 99.0, 95.0, 95.5),     # crow 2
            (100.0, 100.0, 93.5, 96.0),   # body 62% but close_pos 38% > 25%
        ])
        sig = _sig(df)
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_doji_zero_range_not_a_crow(self):
        df = _df([
            (100.0, 100.5, 99.5, 100.0),
            (100.0, 100.5, 96.5, 97.0),
            (98.5, 99.0, 95.0, 95.5),
            (94.0, 94.0, 94.0, 94.0),     # H == L, range 0
        ])
        sig = _sig(df)
        self.assertFalse(bool(sig["short_entry"].any()))
        ind = indicators.add_indicators(df)
        self.assertFalse(bool(ind["long_bodied_down"].iloc[3]))

    def test_short_exit_first_bullish_close(self):
        sig = _sig(_crows_df())
        # Bar 4 is a down bar (no exit), bar 5 is the first bullish close.
        self.assertFalse(bool(sig["short_exit"].iloc[4]))
        self.assertTrue(bool(sig["short_exit"].iloc[5]))
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [5])

    def test_no_longs_ever(self):
        sig = _sig(_crows_df())
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["long_exit"].any()))
        sig2 = _sig(_flat_df(2000))
        self.assertFalse(bool(sig2["long_entry"].any()))
        self.assertFalse(bool(sig2["long_exit"].any()))

    def test_relaxed_variant_fires_without_open_within_body(self):
        df = _df([
            (100.0, 100.5, 99.5, 100.0),
            (101.0, 101.5, 97.5, 98.0),
            (102.0, 102.5, 95.5, 96.0),  # opens outside prior body
            (97.0, 97.5, 92.5, 93.0),
        ])
        self.assertFalse(bool(_sig(df)["short_entry"].any()))
        relaxed = _sig(df, require_open_within_body=False)
        self.assertEqual(relaxed.index[relaxed["short_entry"]].tolist(), [3])

    def test_no_nan_and_boolean_signals(self):
        sig = _sig(_flat_df(2000))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)
        ind = indicators.add_indicators(_flat_df(2000))
        self.assertFalse(ind["three_black_crows"].isna().any())

    def test_no_lookahead_truncation(self):
        full = _flat_df(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (150, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("body_frac", "close_pos", "long_bodied_down",
                        "three_black_crows", "atr14"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = _sig(_flat_df(5))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)

    def test_registration_imports_cleanly(self):
        import strategies.three_black_crows as mod

        self.assertEqual(mod.SPEC.slug, "three_black_crows")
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
        self.assertFalse(risk.RISK.allow_longs)
        self.assertTrue(risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 10)


if __name__ == "__main__":
    unittest.main()
