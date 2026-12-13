"""Unit tests for winner_mfe_mae. Synthetic only: no network,
no data/ cache.

Run from repo root:
    python3 -m unittest strategies.winner_mfe_mae.test_winner_mfe_mae
"""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_mfe_mae import mfe_mae as mm
from strategies.winner_mfe_mae import risk as cfg

H = 3_600_000
T0 = 1773525600000


def bars(rows):
    """rows: (h, l) per hourly bar starting at T0."""
    return pd.DataFrame({
        "t": [T0 + i * H for i in range(len(rows))],
        "o": [100.0] * len(rows),
        "h": [r[0] for r in rows], "l": [r[1] for r in rows],
        "c": [100.0] * len(rows), "v": [1.0] * len(rows),
    })


def trade(side="long", entry_i=0, exit_i=2, entry=100.0, qty=10.0,
          gross=5.0, fees=0.9, slug="hammer", coin="BTC"):
    return {"underlying": slug, "coin": coin, "side": side,
            "entry_t": T0 + entry_i * H, "exit_t": T0 + exit_i * H,
            "entry_px": entry, "qty": qty, "gross_pnl": gross,
            "fees_usd": fees, "net_pnl": gross - fees}


# Long from 100: best high 101 (+100bp), worst low 99.4 (-60bp).
BARS = {"BTC": bars([(100.5, 99.8), (101.0, 99.4), (100.6, 100.1),
                     (103.0, 90.0)])}  # bar 3 is after exit: excluded


class TestExcursions(unittest.TestCase):
    def test_long_mfe_mae_capture_giveback(self):
        exc = mm.compute_excursions(pd.DataFrame([trade()]), BARS)
        r = exc.iloc[0]
        self.assertAlmostEqual(r["mfe_bp"], 100.0)
        self.assertAlmostEqual(r["mae_bp"], -60.0)
        self.assertAlmostEqual(r["mfe_usd"], 10.0)   # 100bp of $1000
        self.assertAlmostEqual(r["mae_usd"], -6.0)
        self.assertAlmostEqual(r["capture_ratio"], 0.5)
        self.assertAlmostEqual(r["giveback_usd"], 5.0)
        self.assertAlmostEqual(r["giveback_bp"], 50.0)
        self.assertTrue(r["ever_plus_50bp"])
        self.assertTrue(r["ever_minus_50bp"])
        self.assertEqual(r["bars_walked"], 3)
        self.assertTrue(r["is_winner"])

    def test_short_mirror(self):
        # Short from 100: best low 99 (-100bp favourable),
        # worst high 100.4 (+40bp adverse -> MAE -40bp).
        b = {"BTC": bars([(100.4, 99.6), (100.2, 99.0), (100.1, 99.5)])}
        exc = mm.compute_excursions(
            pd.DataFrame([trade(side="short", gross=8.0)]), b)
        r = exc.iloc[0]
        self.assertAlmostEqual(r["mfe_bp"], 100.0)
        self.assertAlmostEqual(r["mae_bp"], -40.0)
        self.assertAlmostEqual(r["capture_ratio"], 0.8)
        self.assertFalse(r["ever_minus_50bp"])

    def test_loser_negative_capture(self):
        exc = mm.compute_excursions(
            pd.DataFrame([trade(gross=-4.0)]), BARS)
        r = exc.iloc[0]
        self.assertAlmostEqual(r["capture_ratio"], -0.4)
        self.assertAlmostEqual(r["giveback_usd"], 14.0)
        self.assertFalse(r["is_winner"])

    def test_zero_mfe_capture_nan_and_excluded(self):
        b = {"BTC": bars([(100.0, 99.0), (99.5, 98.0), (99.0, 98.5)])}
        exc = mm.compute_excursions(
            pd.DataFrame([trade(gross=-10.0)]), b)
        self.assertTrue(np.isnan(exc.iloc[0]["capture_ratio"]))
        s = mm.summarize_group(exc)
        self.assertEqual(s["capture_excluded_mfe_zero"], 1)
        self.assertIsNone(s["capture_ratio"]["median"])

    def test_missing_bars_and_bad_side_raise(self):
        with self.assertRaises(ValueError):
            mm.compute_excursions(
                pd.DataFrame([trade(entry_i=10, exit_i=11)]), BARS)
        with self.assertRaises(ValueError):
            mm.compute_excursions(
                pd.DataFrame([trade(side="flat")]), BARS)

    def test_missing_column_raises(self):
        with self.assertRaises(ValueError):
            mm.compute_excursions(pd.DataFrame([{"coin": "BTC"}]), BARS)


class TestSummarizeAndGate(unittest.TestCase):
    def _exc(self):
        rows = [
            trade(gross=5.0),                              # winner, cap .5, MAE -60
            trade(gross=2.0, slug="day_of_week_effect"),   # winner, cap .2
            trade(gross=-4.0, coin="ETH"),                 # loser
        ]
        b = dict(BARS)
        b["ETH"] = BARS["BTC"]
        return mm.compute_excursions(pd.DataFrame(rows), b)

    def test_winner_loser_split(self):
        s = mm.summarize(self._exc(), cfg.UNDERLYINGS, cfg.COINS)
        self.assertEqual(s["overall"]["trades"], 3)
        self.assertEqual(s["winners"]["trades"], 2)
        self.assertEqual(s["losers"]["trades"], 1)
        self.assertAlmostEqual(s["overall"]["win_rate"], 2 / 3)
        self.assertAlmostEqual(
            s["winners"]["capture_ratio"]["median"], 0.35)
        self.assertAlmostEqual(s["winners"]["mae_bp"]["median"], -60.0)
        self.assertEqual(s["by_coin"]["HYPE"]["trades"], 0)
        self.assertAlmostEqual(s["overall"]["pct_ever_plus_50bp"], 1.0)

    def test_gate_boundary_mae_strict(self):
        # Overall median capture is 0.2 (loser drags it); median
        # winner MAE exactly -60 fails cond 2 (must be > -60).
        gate = mm.evaluate_gate(mm.summarize(
            self._exc(), cfg.UNDERLYINGS, cfg.COINS))
        self.assertAlmostEqual(gate["median_capture_ratio"], 0.2)
        self.assertFalse(gate["capture_condition"])
        self.assertAlmostEqual(gate["median_winner_mae_bp"], -60.0, places=6)
        # Boundary: capture exactly 0.35 passes cond 1 (>=);
        # winner MAE exactly -60 fails cond 2 (strict >).
        edge = mm.evaluate_gate(
            {"overall": {"capture_ratio": {"median": 0.35}},
             "winners": {"mae_bp": {"median": -60.0}}})
        self.assertTrue(edge["capture_condition"])
        self.assertFalse(edge["winner_mae_condition"])
        self.assertFalse(gate["passes"])

    def test_gate_pass_and_fail_closed_empty(self):
        summary = {"overall": {"capture_ratio": {"median": 0.5}},
                   "winners": {"mae_bp": {"median": -30.0}}}
        self.assertTrue(mm.evaluate_gate(summary)["passes"])
        s = mm.summarize_group(pd.DataFrame())
        self.assertEqual(s["trades"], 0)
        gate = mm.evaluate_gate({"overall": s, "winners": s})
        self.assertFalse(gate["passes"])

    def test_risk_window_and_gate_constants(self):
        self.assertEqual(cfg.START_MS, 1773525600000)
        self.assertEqual(cfg.END_MS, 1797170400000)
        self.assertEqual(cfg.GATE_MIN_MEDIAN_CAPTURE, 0.35)
        self.assertEqual(cfg.GATE_MIN_MEDIAN_WINNER_MAE_BP, -60.0)


if __name__ == "__main__":
    unittest.main()
