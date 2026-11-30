"""Cross-sectional momentum tests. Network-free, synthetic data only."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.cross_sectional_momentum import indicators, risk, signals

T0 = 1699747200000  # 2023-11-12 00:00 UTC (a Sunday)


def _mk(closes, t0=T0):
    closes = np.asarray(closes, dtype=float)
    n = len(closes)
    t = (t0 + np.arange(n) * 3_600_000).astype("int64")
    return pd.DataFrame(
        {
            "t": t,
            "o": closes,
            "h": closes * 1.001,
            "l": closes * 0.999,
            "c": closes,
            "v": np.full(n, 100.0),
        }
    )


def _flat(n_bars=130, c=100.0):
    return _mk([c] * n_bars)


def _step_frames():
    """A +10%, B +2%, C -5% over the formation window.

    All coins flat at 100 for bars 0..95, then step at bar 96
    (A 110, B 102, C 95) and hold. mom first becomes valid at
    bar 96 (c[72]/c[0]); the stepped levels enter mom at bar
    120 (c[96]/c[24]).
    """
    n = 130
    a = [100.0] * 96 + [110.0] * (n - 96)
    b = [100.0] * 96 + [102.0] * (n - 96)
    c = [100.0] * 96 + [95.0] * (n - 96)
    return {"BTC": _mk(a), "ETH": _mk(b), "HYPE": _mk(c)}


def _rank_change_frames():
    """Ranks flip at bar 120: A 3->1, C 2->3.

    A: 100 (0..49), 90 (50..95), 110 (96..129)
    B: 100 (0..59), 105 (60..129)
    C: 100 (0..95), 95 (96..129)
    At bar 119 mom is A -10% / B +5% / C 0% (ranks B1 C2 A3);
    at bar 120 mom is A +10% / B +5% / C -5% (ranks A1 B2 C3).
    """
    n = 130
    a = [100.0] * 50 + [90.0] * 46 + [110.0] * (n - 96)
    b = [100.0] * 60 + [105.0] * (n - 60)
    c = [100.0] * 96 + [95.0] * (n - 96)
    return {"BTC": _mk(a), "ETH": _mk(b), "HYPE": _mk(c)}


class TestMomentumValues(unittest.TestCase):
    def test_mom_hand_checked(self):
        # Coin flat 100 for bars 0..95, then 110 from bar 96.
        # mom[120] = c[96]/c[24] - 1 = 110/100 - 1 = 0.10;
        # mom[119] = c[95]/c[23] - 1 = 0.
        frames = {"BTC": _mk([100.0] * 96 + [110.0] * 34),
                  "ETH": _flat(), "HYPE": _flat()}
        ind = indicators.add_indicators_multi(frames)
        self.assertAlmostEqual(ind["BTC"]["mom72"].iloc[120], 0.10)
        self.assertAlmostEqual(ind["BTC"]["mom72"].iloc[119], 0.0)
        self.assertAlmostEqual(ind["BTC"]["mom72"].iloc[96], 0.0)

    def test_mom_first_valid_at_bar_96(self):
        ind = indicators.add_indicators_multi(
            {"BTC": _flat(), "ETH": _flat(), "HYPE": _flat()})
        self.assertTrue(pd.isna(ind["BTC"]["mom72"].iloc[95]))
        self.assertFalse(pd.isna(ind["BTC"]["mom72"].iloc[96]))
        self.assertEqual(ind["BTC"]["mom72"].iloc[96], 0.0)

    def test_ranks_from_formation_returns(self):
        ind = indicators.add_indicators_multi(_step_frames())
        # At bar 120: A +10%, B +2%, C -5% -> ranks 1/2/3.
        self.assertEqual(ind["BTC"]["mom_rank"].iloc[120], 1.0)
        self.assertEqual(ind["ETH"]["mom_rank"].iloc[120], 2.0)
        self.assertEqual(ind["HYPE"]["mom_rank"].iloc[120], 3.0)
        # Before the step enters mom (bar 119) all mom are 0;
        # ranks fall back to deterministic coin order.
        self.assertEqual(ind["BTC"]["mom_rank"].iloc[119], 1.0)
        self.assertEqual(ind["ETH"]["mom_rank"].iloc[119], 2.0)
        self.assertEqual(ind["HYPE"]["mom_rank"].iloc[119], 3.0)

    def test_skip_period_jump_does_not_change_mom(self):
        # A jump inside the skipped 24 bars (bar 110) must not
        # change mom[120], which only reads c[96] and c[24].
        closes = [100.0] * 110 + [200.0] * 10 + [100.0] * 20
        frames = {"BTC": _mk(closes), "ETH": _flat(), "HYPE": _flat()}
        ind = indicators.add_indicators_multi(frames)
        self.assertAlmostEqual(ind["BTC"]["mom72"].iloc[120], 0.0)
        self.assertAlmostEqual(ind["BTC"]["mom72"].iloc[119], 0.0)
        # ...but the jump DOES enter mom once it ages past the
        # skip: mom[134] reads c[110] = 200 vs c[38] = 100.
        self.assertAlmostEqual(ind["BTC"]["mom72"].iloc[134], 1.0)

    def test_ranks_align_by_timestamp_not_row(self):
        # HYPE's cache starts 2 bars later than BTC/ETH; ranks
        # must still compare the same timestamp.
        frames = _step_frames()
        frames["HYPE"] = _mk([100.0] * 94 + [95.0] * 34,
                             t0=T0 + 2 * 3_600_000)
        ind = indicators.add_indicators_multi(frames)
        # At the shared timestamp T0+120h the HYPE step (which
        # starts at its own bar 94 == T0+96h) is in mom.
        hype = ind["HYPE"]
        row = hype[hype["t"] == T0 + 120 * 3_600_000].iloc[0]
        self.assertEqual(row["mom_rank"], 3.0)
        self.assertAlmostEqual(row["mom72"], -0.05)


class TestMomentumSignals(unittest.TestCase):
    def test_long_entry_fires_on_becoming_rank1(self):
        sig = signals.add_signals_multi(
            indicators.add_indicators_multi(_rank_change_frames()))
        self.assertTrue(sig["BTC"]["long_entry"].iloc[120])
        # A was rank 3 at bar 119, rank 1 at 120, mom +10% > 0.

    def test_short_entry_fires_on_becoming_rank3(self):
        sig = signals.add_signals_multi(
            indicators.add_indicators_multi(_rank_change_frames()))
        self.assertTrue(sig["HYPE"]["short_entry"].iloc[120])
        # C was rank 2 at bar 119, rank 3 at 120, mom -5% < 0.

    def test_no_entry_when_rank_unchanged(self):
        # In _step_frames the tie-break ranks at bar 96 (1/2/3)
        # already equal the stepped ranks at bar 120, so no
        # rank ever changes and no entry ever fires.
        sig = signals.add_signals_multi(
            indicators.add_indicators_multi(_step_frames()))
        for coin in ("BTC", "ETH", "HYPE"):
            self.assertFalse(sig[coin]["long_entry"].any(), coin)
            self.assertFalse(sig[coin]["short_entry"].any(), coin)
        # In _rank_change_frames the ranks settle after the
        # flip at bar 120, so nothing fires from bar 121 on.
        sig2 = signals.add_signals_multi(
            indicators.add_indicators_multi(_rank_change_frames()))
        self.assertFalse(sig2["BTC"]["long_entry"].iloc[121:].any())
        self.assertFalse(sig2["HYPE"]["short_entry"].iloc[121:].any())

    def test_no_long_entry_when_rank1_mom_negative(self):
        # All coins down at bar 120: A -1% is rank 1, but mom
        # < 0 must block the long. C was rank 1 before (it
        # stepped UP early, +5% in mom at bar 96) and falls to
        # rank 3 with mom -10%, so the short fires.
        n = 130
        frames = {
            "BTC": _mk([100.0] * 96 + [99.0] * (n - 96)),
            "ETH": _mk([100.0] * 96 + [95.0] * (n - 96)),
            "HYPE": _mk([100.0] * 60 + [105.0] * 36 + [90.0] * (n - 96)),
        }
        sig = signals.add_signals_multi(
            indicators.add_indicators_multi(frames))
        self.assertEqual(sig["HYPE"]["mom_rank"].iloc[119], 1.0)
        self.assertEqual(sig["BTC"]["mom_rank"].iloc[120], 1.0)
        self.assertFalse(sig["BTC"]["long_entry"].any())
        self.assertTrue(sig["HYPE"]["short_entry"].iloc[120])

    def test_no_short_entry_when_rank3_mom_positive(self):
        # All coins up at bar 120: C +1% is rank 3, but mom >
        # 0 must block the short. A was rank 3 before (it
        # stepped DOWN early, -10% in mom at bar 96) and rises
        # to rank 1 with mom +10%, so the long fires.
        n = 130
        frames = {
            "BTC": _mk([100.0] * 60 + [90.0] * 36 + [110.0] * (n - 96)),
            "ETH": _mk([100.0] * 96 + [105.0] * (n - 96)),
            "HYPE": _mk([100.0] * 96 + [101.0] * (n - 96)),
        }
        sig = signals.add_signals_multi(
            indicators.add_indicators_multi(frames))
        self.assertEqual(sig["BTC"]["mom_rank"].iloc[119], 3.0)
        self.assertEqual(sig["HYPE"]["mom_rank"].iloc[120], 3.0)
        self.assertFalse(sig["HYPE"]["short_entry"].any())
        self.assertTrue(sig["BTC"]["long_entry"].iloc[120])

    def test_exits_when_rank_lost(self):
        sig = signals.add_signals_multi(
            indicators.add_indicators_multi(_rank_change_frames()))
        # At bar 120 A is rank 1 and C is rank 3: no exits.
        self.assertFalse(sig["BTC"]["long_exit"].iloc[120])
        self.assertFalse(sig["HYPE"]["short_exit"].iloc[120])
        # Every other coin is not rank 1 / not rank 3 there.
        self.assertTrue(sig["ETH"]["long_exit"].iloc[120])
        self.assertTrue(sig["BTC"]["short_exit"].iloc[120])
        # At bar 119 A is rank 3 (not 1) and C is rank 2 (not 3).
        self.assertTrue(sig["BTC"]["long_exit"].iloc[119])
        self.assertTrue(sig["HYPE"]["short_exit"].iloc[119])

    def test_flat_coins_no_entries(self):
        sig = signals.add_signals_multi(
            indicators.add_indicators_multi(
                {"BTC": _flat(), "ETH": _flat(), "HYPE": _flat()}))
        for coin in ("BTC", "ETH", "HYPE"):
            self.assertFalse(sig[coin]["long_entry"].any(), coin)
            self.assertFalse(sig[coin]["short_entry"].any(), coin)


class TestMomentumHygiene(unittest.TestCase):
    def test_no_nan_and_boolean_signals(self):
        sig = signals.add_signals_multi(
            indicators.add_indicators_multi(_step_frames()))
        for coin in ("BTC", "ETH", "HYPE"):
            self.assertFalse(sig[coin]["mom_rank"].iloc[100:].isna().any(), coin)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertFalse(sig[coin][col].isna().any(), (coin, col))
                self.assertTrue(set(sig[coin][col].unique()) <= {True, False}, (coin, col))

    def test_no_lookahead_truncation(self):
        full = _rank_change_frames()
        ind_full = indicators.add_indicators_multi(full)
        sig_full = signals.add_signals_multi(ind_full)
        for j in (110, 120, 129):
            trunc = {k: v.iloc[: j + 1] for k, v in full.items()}
            ind_tr = indicators.add_indicators_multi(trunc)
            sig_tr = signals.add_signals_multi(ind_tr)
            for coin in ("BTC", "ETH", "HYPE"):
                for col in ("mom72", "mom_rank"):
                    av, bv = ind_full[coin][col].iloc[j], ind_tr[coin][col].iloc[j]
                    self.assertTrue((pd.isna(av) and pd.isna(bv)) or av == bv, (coin, col, j))
                for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                    self.assertEqual(bool(sig_full[coin][col].iloc[j]),
                                     bool(sig_tr[coin][col].iloc[j]), (coin, col, j))

    def test_short_series_no_crash(self):
        sig = signals.add_signals_multi(
            indicators.add_indicators_multi(
                {"BTC": _flat(5), "ETH": _flat(5), "HYPE": _flat(5)}))
        for coin in ("BTC", "ETH", "HYPE"):
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                self.assertFalse(sig[coin][col].isna().any(), (coin, col))
                self.assertFalse(bool(sig[coin][col].any()), (coin, col))

    def test_registration_imports_cleanly(self):
        import strategies.cross_sectional_momentum as mod

        self.assertEqual(mod.SPEC.slug, "cross_sectional_momentum")
        self.assertEqual(mod.SPEC.warmup_bars, risk.WARMUP)
        self.assertEqual(set(mod.__all__), {"indicators", "signals", "risk", "SPEC"})
        self.assertIs(mod.SPEC.add_indicators, indicators.add_indicators_multi)
        self.assertIs(mod.SPEC.add_signals, signals.add_signals_multi)

    def test_risk_config_sane(self):
        self.assertEqual(risk.RISK.stop_atr_mult, 2.0)
        self.assertEqual(risk.RISK.trail_atr_mult, 3.0)
        self.assertIsNone(risk.RISK.target_atr_mult)
        self.assertEqual(risk.RISK.max_hold_bars, 168)
        self.assertEqual(risk.RISK.risk_frac, 0.01)
        self.assertEqual(risk.RISK.max_leverage, 3.0)
        self.assertEqual(risk.RISK.fee_rate, 0.00045)
        self.assertEqual(risk.RISK.slippage_rate, 0.0001)
        self.assertTrue(risk.RISK.allow_longs and risk.RISK.allow_shorts)
        self.assertEqual(risk.WARMUP, 120)


if __name__ == "__main__":
    unittest.main()
