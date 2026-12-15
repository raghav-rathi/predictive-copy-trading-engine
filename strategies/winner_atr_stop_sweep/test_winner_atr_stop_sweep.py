"""Unit tests for winner_atr_stop_sweep (synthetic, no network)."""
import unittest

from strategies.winner_atr_stop_sweep import risk as cfg
from strategies.winner_atr_stop_sweep.atr_stop import analyze


def _cell(net, pf):
    m = {"trades": 100, "win_rate": 0.5, "net_pnl_usd": net,
         "profit_factor": pf, "expectancy_usd": net / 100.0,
         "max_dd_pct": -3.0}
    return {"per_slug": {"hammer": m}, "combined": m}


class TestScaledRisk(unittest.TestCase):
    def test_only_stop_moves(self):
        base = cfg.RISK_DOWE_HAIRCUT
        scaled = cfg.scaled_risk(base, 1.5)
        self.assertAlmostEqual(scaled.stop_atr_mult,
                               base.stop_atr_mult * 1.5)
        for field in ("trail_atr_mult", "target_atr_mult",
                      "max_hold_bars", "risk_frac", "max_leverage",
                      "fee_rate", "slippage_rate", "atr_window"):
            self.assertEqual(getattr(scaled, field),
                             getattr(base, field))

    def test_baseline_is_2atr_both_underlyings(self):
        self.assertEqual(cfg.RISK_DOWE_HAIRCUT.stop_atr_mult, 2.0)
        self.assertEqual(cfg.RISK_HAMMER_HAIRCUT.stop_atr_mult, 2.0)
        self.assertEqual(cfg.scaled_risk(cfg.RISK, 1.0).stop_atr_mult,
                         cfg.BASELINE_STOP_ATR_MULT)


class TestGate(unittest.TestCase):
    def test_pass_needs_net_and_pf(self):
        cells = {1.0: _cell(1000.0, 1.50), 0.75: _cell(1150.0, 1.56),
                 2.0: _cell(900.0, 1.40)}
        a = analyze(cells)
        self.assertTrue(a["gate"]["passes"])
        self.assertEqual(a["gate"]["best_nonbaseline_scale"], 0.75)

    def test_net_without_pf_fails(self):
        cells = {1.0: _cell(1000.0, 1.50), 1.5: _cell(1200.0, 1.52)}
        self.assertFalse(analyze(cells)["gate"]["passes"])

    def test_pf_without_net_fails(self):
        cells = {1.0: _cell(1000.0, 1.50), 1.5: _cell(1050.0, 1.60)}
        self.assertFalse(analyze(cells)["gate"]["passes"])

    def test_baseline_cannot_pass_itself(self):
        cells = {1.0: _cell(1000.0, 1.50), 0.75: _cell(500.0, 1.10)}
        self.assertFalse(analyze(cells)["gate"]["passes"])

    def test_missing_baseline_fails_closed(self):
        self.assertFalse(analyze({0.75: _cell(1.0, 2.0)})
                         ["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
