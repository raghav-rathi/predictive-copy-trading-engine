"""Renko brick-range breakout tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.renko_breakout import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _mk_from_closes(closes):
    """Bars with TR exactly 10 whenever |dc| <= 10.

    h = max(c[i], c[i-1]), l = min(...) widened to a 10-point range
    when the bar's own range is smaller, so every bar has TR = 10
    and ATR(14) converges to exactly 10 -> brick exactly 10.
    """
    c = np.asarray(closes, dtype=float)
    n = len(c)
    t = (T0 + np.arange(n) * 3_600_000).astype("int64")
    o = np.empty(n)
    h = np.empty(n)
    l = np.empty(n)
    for i in range(n):
        prev = c[i - 1] if i > 0 else c[0]
        o[i] = prev
        hi = max(c[i], prev)
        lo = min(c[i], prev)
        h[i] = hi
        l[i] = lo if hi - lo >= 10 else hi - 10
    return pd.DataFrame(
        {"t": t, "o": o, "h": h, "l": l, "c": c, "v": np.full(n, 100.0)}
    )


def _flat(n_bars=70, c=105.0):
    return _mk_from_closes([c] * n_bars)


# Full scenario: flat 70 bars, up run 115..165, down run 155..85,
# rally 95..185. Brick = 10 throughout.
_SCENARIO = (
    [105.0] * 70
    + [115., 125., 135., 145., 155., 165.]
    + [155., 145., 135., 125., 115., 105., 95., 85.]
    + [95., 105., 115., 125., 135., 145., 155., 165., 175., 185.]
)


class TestRenkoBricks(unittest.TestCase):
    def test_brick_is_one_times_atr(self):
        ind = indicators.add_indicators(_mk_from_closes(_SCENARIO))
        # ATR(14) is exactly 10 on this series (TR = 10 every bar).
        self.assertTrue(np.allclose(ind["atr14"].iloc[20:], 10.0))
        self.assertTrue(np.allclose(ind["brick"].iloc[20:], 10.0))
        self.assertTrue(np.allclose(ind["brick"].iloc[20:], ind["atr14"].iloc[20:]))

    def test_up_brick_tops_hand_checked(self):
        ind = indicators.add_indicators(_mk_from_closes(_SCENARIO))
        # Up bricks complete at closes 115..165 (bars 70..75):
        # tops 115, 125, 135, 145, 155, 165. top20 needs 5 bricks.
        self.assertTrue(pd.isna(ind["renko_top20"].iloc[73]))
        self.assertAlmostEqual(ind["renko_top20"].iloc[74], 155.0)
        self.assertAlmostEqual(ind["renko_top20"].iloc[75], 165.0)
        # Level freezes while price pulls back (no new up bricks).
        self.assertAlmostEqual(ind["renko_top20"].iloc[80], 165.0)

    def test_reversal_needs_two_bricks(self):
        # Up run to edge 165 (bar 75); close 155 at bar 76 is only
        # one brick below the edge -- no reversal, no down brick.
        df = _mk_from_closes(_SCENARIO[:77])
        ind = indicators.add_indicators(df)
        self.assertAlmostEqual(ind["renko_top20"].iloc[76], 165.0)
        self.assertTrue(pd.isna(ind["renko_bot20"].iloc[76]))
        # Close 145 at bar 77 is two bricks below 165: reversal.
        # One down brick is recorded, bottom = 165 - 2*10 = 145.
        df = _mk_from_closes(_SCENARIO[:78])
        ind = indicators.add_indicators(df)
        self.assertAlmostEqual(ind["renko_top20"].iloc[77], 165.0)
        self.assertTrue(pd.isna(ind["renko_bot20"].iloc[77]))  # only 1 down brick

    def test_down_brick_bottoms_hand_checked(self):
        ind = indicators.add_indicators(_mk_from_closes(_SCENARIO))
        # Down bricks after the bar-77 reversal: bottoms 145, 135,
        # 125, 115, 105, 95, 85 (bars 77..83). bot20 needs 5.
        self.assertTrue(pd.isna(ind["renko_bot20"].iloc[80]))
        self.assertAlmostEqual(ind["renko_bot20"].iloc[81], 105.0)
        self.assertAlmostEqual(ind["renko_bot20"].iloc[82], 95.0)
        self.assertAlmostEqual(ind["renko_bot20"].iloc[83], 85.0)
        # bot20 is the MIN of the last 20 down bottoms.
        self.assertAlmostEqual(ind["renko_bot20"].iloc[90], 85.0)

    def test_multi_brick_jump_in_one_bar(self):
        # Close jumps 105 -> 130 in one bar: TR = 25, so ATR ticks
        # up to 10 + 15/14 = 11.0714 and the brick grows with it.
        # Bricks complete at 105+11.0714 = 116.0714 and
        # 116.0714+11.0714 = 127.1428 (a third would need 138.21).
        df = _mk_from_closes([105.0] * 70 + [130., 140., 150., 160., 170.])
        ind = indicators.add_indicators(df)
        self.assertAlmostEqual(ind["brick"].iloc[70], 11.071428571428573)
        self.assertTrue(pd.isna(ind["renko_top20"].iloc[72]))
        # 5th brick completes at bar 73 (ATR decays back toward 10
        # on the TR=10 bars, so the 5th top is 159.9194, not 160).
        self.assertAlmostEqual(ind["renko_top20"].iloc[73], 159.91943461057895)

    def test_levels_forward_filled(self):
        ind = indicators.add_indicators(_mk_from_closes(_SCENARIO))
        # No new up bricks bars 76..91, so top20 is flat at 165.
        self.assertTrue((ind["renko_top20"].iloc[76:92] == 165.0).all())
        # No new down bricks bars 84..93, so bot20 is flat at 85.
        self.assertTrue((ind["renko_bot20"].iloc[84:94] == 85.0).all())


class TestRenkoSignals(unittest.TestCase):
    def test_long_entry_fires_on_breakout_above_old_top(self):
        sig = signals.add_signals(indicators.add_indicators(_mk_from_closes(_SCENARIO)))
        # Rally: close 175 at bar 92 crosses above the frozen
        # prior top20 = 165 (close 165 at bar 91 was not above it).
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [92])

    def test_no_long_entry_in_straight_uptrend(self):
        # In the up run itself the level ratchets up with price,
        # so the close never crosses above the prior bar's top20.
        df = _mk_from_closes(_SCENARIO[:76])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["long_entry"]].tolist(), [])

    def test_short_entry_fires_on_breakdown_below_old_bottom(self):
        closes = _SCENARIO + [175., 165., 155., 145., 135., 125., 115., 105., 95., 85., 75.]
        sig = signals.add_signals(indicators.add_indicators(_mk_from_closes(closes)))
        # Fall: close 75 at bar 104 crosses below the frozen
        # prior bot20 = 85 (close 85 at bar 103 was not below it).
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [104])

    def test_no_short_entry_while_above_bot20(self):
        df = _mk_from_closes(_SCENARIO[:94])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertEqual(sig.index[sig["short_entry"]].tolist(), [])

    def test_exits_are_the_mirror_crosses(self):
        closes = _SCENARIO + [175., 165., 155., 145., 135., 125., 115., 105., 95., 85., 75.]
        sig = signals.add_signals(indicators.add_indicators(_mk_from_closes(closes)))
        # short_exit fires on the same cross above top20 as long_entry.
        self.assertEqual(sig.index[sig["short_exit"]].tolist(), [92])
        # long_exit fires on the same cross below bot20 as short_entry.
        self.assertEqual(sig.index[sig["long_exit"]].tolist(), [104])

    def test_own_bar_brick_cannot_trigger(self):
        # Bar 75 completes the 165 brick AND closes at 165; the
        # signal judges against top20.shift(1) = 155, but the close
        # at bar 74 (155) was not above it, so no cross fires --
        # the breakout only fires when a LATER close exceeds the
        # frozen level (bar 92 in the full scenario).
        df = _mk_from_closes(_SCENARIO[:76])
        sig = signals.add_signals(indicators.add_indicators(df))
        self.assertFalse(bool(sig["long_entry"].iloc[75]))


class TestRenkoHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertFalse(sig["atr14"].iloc[100:].isna().any())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertTrue(set(sig[col].unique()) <= {True, False}, col)

    def test_flat_bars_no_bricks_no_signals(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(2000)))
        self.assertTrue(sig["renko_top20"].isna().all())
        self.assertTrue(sig["renko_bot20"].isna().all())
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(bool(sig[col].any()), col)

    def test_nan_close_no_crash(self):
        df = _flat(70)
        df.loc[30, "c"] = np.nan
        sig = signals.add_signals(indicators.add_indicators(df))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)

    def test_no_lookahead_truncation(self):
        full = _mk_from_closes(_SCENARIO)
        ind_full = indicators.add_indicators(full)
        sig_full = signals.add_signals(ind_full)
        for j in (75, 85, 93):
            ind_tr = indicators.add_indicators(full.iloc[: j + 1])
            for col in ("renko_top20", "renko_bot20", "atr14", "brick"):
                av, bv = ind_full[col].iloc[j], ind_tr[col].iloc[j]
                self.assertTrue(
                    (pd.isna(av) and pd.isna(bv)) or av == bv, (col, j)
                )
            sig_tr = signals.add_signals(ind_tr)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertEqual(bool(sig_full[col].iloc[j]), bool(sig_tr[col].iloc[j]), (col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals(indicators.add_indicators(_flat(5)))
        for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertFalse(sig[col].isna().any(), col)
            self.assertFalse(bool(sig[col].any()), col)

    def test_registration_imports_cleanly(self):
        import strategies.renko_breakout as mod

        self.assertEqual(mod.SPEC.slug, "renko_breakout")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 200)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs and risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 200)


if __name__ == "__main__":
    unittest.main()
