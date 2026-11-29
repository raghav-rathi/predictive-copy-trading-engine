"""Volume Price Trend (VPT) tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.vpt import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _df(closes, volumes=None, n_bars=None):
    """Hourly bars from T0 with the given closes (and volumes)."""
    c = np.asarray(closes, dtype=float)
    n = len(c) if n_bars is None else n_bars
    v = np.full(n, 100.0) if volumes is None else np.asarray(volumes, dtype=float)
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + 0.5
    l = np.minimum(o, c) - 0.5
    t = (T0 + np.arange(n) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {"t": t, "o": o, "h": h, "l": l, "c": c, "v": v}
    )


def _flat_df(n_bars=504, seed=1):
    rng = np.random.default_rng(seed)
    c = 100.0 + rng.normal(0, 0.5, n_bars).cumsum()
    return _df(c)


def _loop_vpt(c, v):
    """Independent loop implementation of VPT for cross-checking."""
    out = [0.0]
    for i in range(1, len(c)):
        out.append(out[-1] + v[i] * (c[i] - c[i - 1]) / c[i - 1])
    return np.array(out)


def _loop_ema(x, n):
    """Independent loop EMA (span n, adjust=False), NaN until n bars.

    pandas ewm(adjust=False) seeds recursively from x[0] and only
    starts emitting once min_periods=n values have been seen.
    """
    alpha = 2.0 / (n + 1)
    out = np.full(len(x), np.nan)
    if len(x) == 0:
        return out
    ema = x[0]
    for i in range(1, len(x)):
        ema = alpha * x[i] + (1 - alpha) * ema
        if i >= n - 1:
            out[i] = ema
    return out


class TestVpt(unittest.TestCase):
    def test_vpt_hand_checked_three_bars(self):
        # closes 100 -> 110 -> 99, volumes 10, 20, 30.
        # bar 0: 0. bar 1: 20 * 0.10 = +2. bar 2: 30 * (-11/110) = -3.
        df = _df([100.0, 110.0, 99.0], volumes=[10.0, 20.0, 30.0])
        ind = indicators.add_indicators(df)
        np.testing.assert_allclose(ind["vpt"].to_numpy(), [0.0, 2.0, -1.0])

    def test_vpt_matches_loop_implementation(self):
        df = _flat_df(300)
        ind = indicators.add_indicators(df)
        expected = _loop_vpt(df["c"].to_numpy(), df["v"].to_numpy())
        np.testing.assert_allclose(ind["vpt"].to_numpy(), expected, rtol=1e-9)

    def test_vpt_first_bar_zero_and_flat_price_zero(self):
        df = _df(np.full(50, 100.0))
        ind = indicators.add_indicators(df)
        self.assertEqual(ind["vpt"].iloc[0], 0.0)
        self.assertTrue((ind["vpt"] == 0.0).all())

    def test_vpt_zero_volume_bars_add_nothing(self):
        # Rising closes with zero volume on the 2nd bar: VPT flat there.
        df = _df([100.0, 110.0, 121.0], volumes=[10.0, 0.0, 10.0])
        ind = indicators.add_indicators(df)
        np.testing.assert_allclose(ind["vpt"].to_numpy(), [0.0, 0.0, 1.0])

    def test_signal_ema_hand_checked(self):
        # VPT all 0 for 11 bars, then +1 per bar. EMA(9), alpha=0.2:
        # bar 11: 0.2*1 + 0.8*0 = 0.2.
        closes = [100.0] * 11
        for k in range(1, 11):
            closes.append(closes[-1] * 1.01)  # ~+1% per bar, vol 100 -> ~+1 VPT
        df = _df(closes)
        ind = indicators.add_indicators(df)
        self.assertTrue(np.isnan(ind["vpt_signal"].iloc[7]))
        self.assertEqual(ind["vpt_signal"].iloc[8], 0.0)  # first valid EMA bar
        # VPT[10] = 0, VPT[11] ~= +1 -> EMA[11] ~= 0.2.
        self.assertAlmostEqual(ind["vpt_signal"].iloc[11], 0.2, places=2)

    def test_signal_ema_matches_loop(self):
        df = _flat_df(300)
        ind = indicators.add_indicators(df)
        expected = _loop_ema(ind["vpt"].to_numpy(), 9)
        np.testing.assert_allclose(
            ind["vpt_signal"].to_numpy(), expected, rtol=1e-9, equal_nan=True
        )

    def test_cross_fires_on_right_bars(self):
        # Flat 10 bars, then +1%/bar for 10 bars, then -1%/bar for 10 bars.
        closes = [100.0] * 11
        for _ in range(10):
            closes.append(closes[-1] * 1.01)
        for _ in range(10):
            closes.append(closes[-1] * 0.99)
        df = _df(closes)
        sig = signals.add_signals(indicators.add_indicators(df))
        # VPT leaves 0 at bar 11; cross above fires there.
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [11])
        # VPT peaks at bar 20 then falls through the signal line once.
        self.assertEqual(len(sig.index[sig["short_entry"]].tolist()), 1)
        cross_dn = sig.index[sig["short_entry"]].tolist()[0]
        self.assertGreater(cross_dn, 20)
        # Exits mirror the opposite entries.
        self.assertEqual(sig.index[sig["long_exit"]].tolist(),
                         sig.index[sig["short_entry"]].tolist())
        self.assertEqual(sig.index[sig["short_exit"]].tolist(),
                         sig.index[sig["long_entry"]].tolist())

    def test_cross_matches_independent_loop(self):
        df = _flat_df(500)
        sig = signals.add_signals(indicators.add_indicators(df))
        vpt = sig["vpt"].to_numpy()
        ema = _loop_ema(vpt, 9)
        up = (vpt[1:] > ema[1:]) & (vpt[:-1] <= ema[:-1])
        dn = (vpt[1:] < ema[1:]) & (vpt[:-1] >= ema[:-1])
        self.assertEqual(sig.index[sig["long_entry"]].tolist(),
                         (np.where(up)[0] + 1).tolist())
        self.assertEqual(sig.index[sig["short_entry"]].tolist(),
                         (np.where(dn)[0] + 1).tolist())

    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat_df(2000)))
        self.assertFalse(sig["vpt"].isna().any())
        self.assertFalse(sig["vpt_signal"].iloc[100:].isna().any())
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_no_lookahead_truncation(self):
        full = _flat_df(600)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (150, 300, 599):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("vpt", "vpt_signal", "atr14"):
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
        self.assertFalse(bool(sig["long_entry"].any()))
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_zero_line_variant(self):
        # Flat then rising: VPT crosses zero upward once, at bar 11.
        closes = [100.0] * 11
        for _ in range(10):
            closes.append(closes[-1] * 1.01)
        df = _df(closes)
        sig = signals.add_signals(indicators.add_indicators(df), use_zero_line=True)
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [11])
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_registration_imports_cleanly(self):
        import strategies.vpt as mod

        self.assertEqual(mod.SPEC.slug, "vpt")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(mod.SPEC.source_name, "Volume Price Trend — Joseph Granville")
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
