"""Unit tests for winner_exit_ablation. Synthetic only: no network,
no data/ cache.

Run from repo root:
    python3 -m unittest strategies.winner_exit_ablation.test_winner_exit_ablation
"""

import unittest

import numpy as np
import pandas as pd

from strategies.backtest import run_backtest
from strategies.winner_exit_ablation import ablation as ab


def _bars(n=300, crash_at=None):
    """Flat-ish synthetic bars with long entry/exit signals."""
    close = np.full(n, 100.0)
    if crash_at is not None:
        # Gradual 100 -> 80 slide: 2xATR stop exits early in the
        # slide; a signal-only exit rides it to the bottom.
        slide = np.linspace(100.0, 80.0, 21)
        close[crash_at:crash_at + 21] = slide
        close[crash_at + 21:] = 80.0
    df = pd.DataFrame({
        "t": np.arange(n) * 3_600_000,
        "o": close, "h": close + 0.2, "l": close - 0.2,
        "c": close, "v": np.ones(n),
        "long_entry": np.zeros(n, bool), "short_entry": np.zeros(n, bool),
        "long_exit": np.zeros(n, bool), "short_exit": np.zeros(n, bool),
    })
    df.loc[50, "long_entry"] = True
    df.loc[200, "long_exit"] = True
    return df


class TestRiskVariants(unittest.TestCase):
    def test_baseline_is_shipped_haircut(self):
        for slug in ab.UNDERLYINGS:
            r = ab.risk_for(slug, "baseline")
            self.assertEqual(r.stop_atr_mult, 2.0)
            self.assertEqual(r.trail_atr_mult, 3.0)
            self.assertIsNone(r.target_atr_mult)
            self.assertAlmostEqual(r.fee_rate + r.slippage_rate, 0.00045)

    def test_no_stop_sizing_identity(self):
        # Notional identical incl. leverage-cap region.
        for slug in ab.UNDERLYINGS:
            base = ab.risk_for(slug, "baseline")
            for variant in ("no_hard_stop", "signal_exit_only",
                            "signal_plus_maxhold"):
                var = ab.risk_for(slug, variant)
                for equity, atr_v, entry in [(10_000, 0.5, 100.0),
                                             (10_000, 0.01, 100.0),
                                             (50_000, 2.0, 47_000.0)]:
                    self.assertAlmostEqual(
                        ab.notional_usd(base, equity, atr_v, entry),
                        ab.notional_usd(var, equity, atr_v, entry),
                        places=6)

    def test_variant_fields(self):
        r = ab.risk_for("hammer", "no_chandelier")
        self.assertIsNone(r.trail_atr_mult)
        self.assertEqual(r.stop_atr_mult, 2.0)
        self.assertEqual(r.max_hold_bars, 120)
        r = ab.risk_for("hammer", "signal_exit_only")
        self.assertIsNone(r.trail_atr_mult)
        self.assertIsNone(r.target_atr_mult)
        self.assertIsNone(r.max_hold_bars)
        r = ab.risk_for("day_of_week_effect", "signal_plus_maxhold")
        self.assertEqual(r.max_hold_bars, 30)
        with self.assertRaises(ValueError):
            ab.risk_for("hammer", "nope")

    def test_no_atr_target_is_identity_config(self):
        for slug in ab.UNDERLYINGS:
            self.assertEqual(ab.risk_for(slug, "no_atr_target"),
                             ab.risk_for(slug, "baseline"))


class TestAblationMechanics(unittest.TestCase):
    def test_hard_stop_fires_baseline_not_no_stop(self):
        df = _bars(crash_at=100)
        base = run_backtest(df, ab.risk_for("hammer", "baseline"),
                            warmup=0, use_funding=False)
        self.assertEqual(len(base.trades), 1)
        self.assertEqual(base.trades.iloc[0]["exit_reason"], "stop")
        # No hard stop + no chandelier (signal-only): rides the crash
        # to the signal exit, far worse loss, same entry sizing.
        sig = run_backtest(df, ab.risk_for("hammer", "signal_exit_only"),
                           warmup=0, use_funding=False)
        self.assertEqual(len(sig.trades), 1)
        self.assertEqual(sig.trades.iloc[0]["exit_reason"], "signal")
        self.assertLess(sig.trades.iloc[0]["net_pnl"],
                        base.trades.iloc[0]["net_pnl"])
        self.assertAlmostEqual(sig.trades.iloc[0]["qty"],
                               base.trades.iloc[0]["qty"], places=9)

    def test_signal_only_no_exit_stays_open(self):
        df = _bars()
        df.loc[200, "long_exit"] = False
        sig = run_backtest(df, ab.risk_for("hammer", "signal_exit_only"),
                           warmup=0, use_funding=False)
        self.assertEqual(len(sig.trades), 0)  # unclosed, uncounted
        diag = run_backtest(df, ab.risk_for("hammer", "signal_plus_maxhold"),
                            warmup=0, use_funding=False)
        self.assertEqual(len(diag.trades), 1)
        self.assertEqual(diag.trades.iloc[0]["exit_reason"], "max_hold")


class TestDiagnosticsAndGate(unittest.TestCase):
    def test_diagnostics(self):
        trades = pd.DataFrame({
            "entry_t": [0, 3_600_000], "exit_t": [7_200_000, 10_800_000],
            "net_pnl": [10.0, -4.0], "exit_reason": ["signal", "stop"],
        })
        d = ab.trade_diagnostics(trades)
        self.assertEqual(d["exit_reasons"], {"signal": 1, "stop": 1})
        self.assertAlmostEqual(d["mean_hold_hours"], 2.0)
        self.assertEqual(d["worst_trade_usd"], -4.0)
        self.assertEqual(ab.trade_diagnostics(pd.DataFrame())["exit_reasons"], {})

    def test_gate_pass_and_sign_flip(self):
        nets = {"baseline": 1000.0, "no_hard_stop": 800.0,
                "no_chandelier": 900.0, "no_atr_target": 1000.0,
                "signal_exit_only": 100.0}
        g = ab.evaluate_gate(nets)
        self.assertTrue(g["passes"])
        self.assertEqual(g["largest_drop_variant"], "signal_exit_only")
        nets["no_chandelier"] = -1.0
        g = ab.evaluate_gate(nets)
        self.assertFalse(g["passes"])
        self.assertEqual(g["sign_flips"], ["no_chandelier"])

    def test_gate_baseline_nonpositive_fails_closed(self):
        nets = {"baseline": -5.0, "no_hard_stop": 10.0,
                "no_chandelier": 10.0, "no_atr_target": -5.0,
                "signal_exit_only": 10.0}
        self.assertFalse(ab.evaluate_gate(nets)["passes"])


if __name__ == "__main__":
    unittest.main()
