"""Ease of Movement tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.eom import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _df(h, l, c, v, t0=T0):
    n = len(h)
    o = np.concatenate([[c[0]], c[:-1]])
    t = (t0 + np.arange(n) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {"t": t, "o": o, "h": np.asarray(h, dtype=float),
         "l": np.asarray(l, dtype=float), "c": np.asarray(c, dtype=float),
         "v": np.asarray(v, dtype=float)}
    )


def _hand_checked_df():
    """Tiny crafted series with hand-computed EOM values.

    bar0: mid 100, no previous midpoint -> EOM_raw NaN
    bar1: mid 102, dist +2, range 20, v 1000 -> 2*20/1000 = 0.04
    bar2: mid 110, dist +8, range 0 (H==L), v 500 -> 0 (guard)
    bar3: mid 115, dist +5, range 20, v 0 -> 0 (guard)
    bar4: mid 120, dist +5, range 20, v 2000 -> 5*20/2000 = 0.05
    """
    h = [110, 112, 110, 125, 130]
    l = [90, 92, 110, 105, 110]
    c = [100, 102, 110, 115, 120]
    v = [1000, 1000, 500, 0, 2000]
    return _df(h, l, c, v)


def _step_df(n_up=30, n_down=30, step=2.0, rng=20.0, vol=1000.0):
    """Midpoint rises `step` per bar for n_up bars, then falls
    `step` per bar for n_down bars. Constant range and volume,
    so EOM_raw is +step*rng/vol on up bars, -step*rng/vol on
    down bars. Bar 0 is the seed (mid 100)."""
    mids = [100.0]
    for _ in range(n_up):
        mids.append(mids[-1] + step)
    for _ in range(n_down):
        mids.append(mids[-1] - step)
    mids = np.asarray(mids)
    h = mids + rng / 2
    l = mids - rng / 2
    return _df(h, l, mids, np.full(len(mids), vol))


def _manual_ema(raw: np.ndarray, span: int = 14) -> np.ndarray:
    """Independent EMA(adjust=False, min_periods=span) loop."""
    alpha = 2.0 / (span + 1)
    out = np.full(len(raw), np.nan)
    ema = None
    valid = 0
    for i, x in enumerate(raw):
        if np.isnan(x):
            continue
        ema = x if ema is None else alpha * x + (1 - alpha) * ema
        valid += 1
        if valid >= span:
            out[i] = ema
    return out


class TestEom(unittest.TestCase):
    def test_eom_raw_hand_checked(self):
        ind = indicators.add_indicators(_hand_checked_df())
        raw = ind["eom_raw"].to_numpy()
        self.assertTrue(np.isnan(raw[0]))
        self.assertAlmostEqual(raw[1], 0.04, places=12)
        self.assertAlmostEqual(raw[2], 0.0, places=12)
        self.assertAlmostEqual(raw[3], 0.0, places=12)
        self.assertAlmostEqual(raw[4], 0.05, places=12)

    def test_zero_range_bar_gives_zero_not_inf(self):
        ind = indicators.add_indicators(_hand_checked_df())
        self.assertEqual(float(ind["eom_raw"].iloc[2]), 0.0)
        self.assertTrue(np.isfinite(ind["eom_raw"].iloc[2]))

    def test_zero_volume_bar_gives_zero_not_inf(self):
        ind = indicators.add_indicators(_hand_checked_df())
        self.assertEqual(float(ind["eom_raw"].iloc[3]), 0.0)
        self.assertTrue(np.isfinite(ind["eom_raw"].iloc[3]))

    def test_first_bar_raw_is_nan(self):
        ind = indicators.add_indicators(_hand_checked_df())
        self.assertTrue(pd.isna(ind["eom_raw"].iloc[0]))

    def test_ema_smoothing_matches_manual_loop(self):
        df = _step_df()
        ind = indicators.add_indicators(df)
        expected = _manual_ema(ind["eom_raw"].to_numpy())
        got = ind["eom"].to_numpy()
        for i, (a, b) in enumerate(zip(got, expected)):
            if np.isnan(b):
                self.assertTrue(np.isnan(a), i)
            else:
                self.assertAlmostEqual(a, b, places=12, msg=f"bar {i}")

    def test_ema_nan_until_14_valid_raw_values(self):
        df = _step_df()
        ind = indicators.add_indicators(df)
        # Raw is NaN at bar 0, valid from bar 1; 14 valid values
        # complete at bar 14, so eom is NaN for bars 0..13.
        self.assertTrue(ind["eom"].iloc[:14].isna().all())
        self.assertFalse(ind["eom"].iloc[14:].isna().any())

    def test_cross_down_fires_on_right_bar(self):
        df = _step_df()  # up 30 bars, then down 30
        sig = signals.add_signals(indicators.add_indicators(df))
        ema = _manual_ema(indicators.add_indicators(df)["eom_raw"].to_numpy())
        expected = [i for i in range(1, len(ema))
                    if not np.isnan(ema[i]) and not np.isnan(ema[i - 1])
                    and ema[i] < 0 and ema[i - 1] >= 0]
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), expected)
        self.assertEqual(len(expected), 1)  # exactly one down-cross
        self.assertFalse(bool(sig["long_entry"].any()))

    def test_cross_up_fires_on_right_bar(self):
        df = _step_df(n_up=0, n_down=30)  # down 30 bars only
        # Build the mirror: fall then rise.
        mids = [100.0]
        for _ in range(30):
            mids.append(mids[-1] - 2.0)
        for _ in range(30):
            mids.append(mids[-1] + 2.0)
        mids = np.asarray(mids)
        df = _df(mids + 10, mids - 10, mids, np.full(len(mids), 1000.0))
        sig = signals.add_signals(indicators.add_indicators(df))
        ema = _manual_ema(indicators.add_indicators(df)["eom_raw"].to_numpy())
        expected = [i for i in range(1, len(ema))
                    if not np.isnan(ema[i]) and not np.isnan(ema[i - 1])
                    and ema[i] > 0 and ema[i - 1] <= 0]
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), expected)
        self.assertEqual(len(expected), 1)  # exactly one up-cross
        self.assertFalse(bool(sig["short_entry"].any()))

    def test_exits_mirror_opposite_cross(self):
        df = _step_df()
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(
            sig.index[sig["long_exit"]].tolist(),
            sig.index[sig["short_entry"]].tolist(),
        )
        self.assertEqual(
            sig.index[sig["short_exit"]].tolist(),
            sig.index[sig["long_entry"]].tolist(),
        )

    def test_no_signals_before_ema_warms_up(self):
        sig = signals.add_signals(indicators.add_indicators(_step_df()))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(bool(sig[col].iloc[:15].any()), col)

    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_step_df(200, 200)))
        self.assertFalse(sig["eom"].iloc[100:].isna().any())
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_no_lookahead_truncation(self):
        full = _step_df(100, 100)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (20, 100, 150, 200):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("eom_raw", "eom", "atr14"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_hand_checked_df()))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)

    def test_registration_imports_cleanly(self):
        import strategies.eom as mod

        self.assertEqual(mod.SPEC.slug, "eom")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(mod.SPEC.source_name, "Ease of Movement — Richard Arms")
        self.assertEqual(
            mod.SPEC.source_url,
            "https://www.investopedia.com/terms/e/easeofmovement.asp",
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
