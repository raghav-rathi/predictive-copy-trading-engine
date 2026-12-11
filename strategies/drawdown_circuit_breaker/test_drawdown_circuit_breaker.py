"""Unit tests for drawdown_circuit_breaker. Synthetic only: no network, no data/.

Run from repo root:
    python3 -m unittest discover -s strategies/drawdown_circuit_breaker -t .
"""

import unittest

from strategies.drawdown_circuit_breaker import breaker as B

DAY = B.DAY_MS


def _stream(specs):
    """specs: list of (entry_day, hold_days, net_pnl) -> parallel arrays."""
    entry = [int(d * DAY) for d, _, _ in specs]
    exit_ = [int((d + h) * DAY) for d, h, _ in specs]
    pnl = [p for _, _, p in specs]
    return entry, exit_, pnl


class TestBaseline(unittest.TestCase):
    def test_baseline_takes_all(self):
        entry, exit_, pnl = _stream([(0, 1, 100.0), (2, 1, -50.0), (4, 1, 25.0)])
        base = B.baseline(entry, exit_, pnl, start_equity=1000.0)
        self.assertEqual(base["trades_taken"], 3)
        self.assertEqual(base["trades_skipped"], 0)
        self.assertAlmostEqual(base["net_pnl_usd"], 75.0)
        self.assertAlmostEqual(base["max_dd_pct"], -50.0 / 1100.0 * 100)


class TestBreaker(unittest.TestCase):
    def test_no_breach_takes_all(self):
        entry, exit_, pnl = _stream([(0, 1, 10.0), (2, 1, -5.0), (4, 1, 10.0)])
        cell = B.simulate_breaker(entry, exit_, pnl, 0.05, 7, start_equity=1000.0)
        self.assertEqual(cell["trades_skipped"], 0)
        self.assertEqual(cell["halts"], 0)
        self.assertEqual(cell["time_halted_days"], 0.0)

    def test_breach_halts_and_skips_cooldown_entries(self):
        # Lose 100 on day 1 (10% DD on 1000) -> entry day 2 triggers halt,
        # entries day 3,5 inside 7d cooldown skipped, day 10 resumes.
        entry, exit_, pnl = _stream([
            (0, 1, -100.0), (2, 1, 10.0), (3, 1, 10.0),
            (5, 1, 10.0), (10, 1, 10.0),
        ])
        cell = B.simulate_breaker(entry, exit_, pnl, 0.05, 7, start_equity=1000.0)
        self.assertEqual(cell["halts"], 1)
        self.assertEqual(cell["trades_taken"], 2)       # day 0 and day 10
        self.assertEqual(cell["trades_skipped"], 3)
        self.assertAlmostEqual(cell["net_pnl_usd"], -90.0)
        self.assertAlmostEqual(cell["time_halted_days"], 7.0)

    def test_peak_reset_prevents_permanent_halt(self):
        # After cooldown equity is still >5% below old peak; with peak
        # reset the next entry must be taken, not re-halted forever.
        entry, exit_, pnl = _stream([
            (0, 1, -100.0), (2, 1, 10.0), (10, 1, 10.0), (12, 1, 10.0),
        ])
        cell = B.simulate_breaker(entry, exit_, pnl, 0.05, 7, start_equity=1000.0)
        self.assertEqual(cell["halts"], 1)
        self.assertEqual(cell["trades_taken"], 3)

    def test_open_trade_closing_during_halt_counts(self):
        # Trade entered day 0 closes day 4 during halt; its profit counts.
        entry, exit_, pnl = _stream([
            (0, 4, 200.0), (1, 1, -100.0), (3, 1, 10.0), (12, 1, 10.0),
        ])
        # At day 3 entry: realized = 1000-100=900, DD 10% -> halt 7d.
        cell = B.simulate_breaker(entry, exit_, pnl, 0.05, 7, start_equity=1000.0)
        self.assertEqual(cell["halts"], 1)
        self.assertAlmostEqual(cell["net_pnl_usd"], 200.0 - 100.0 + 10.0)

    def test_no_lookahead_unclosed_loss_does_not_trigger(self):
        # Loss not yet closed at next entry: no halt.
        entry, exit_, pnl = _stream([(0, 10, -500.0), (2, 1, 10.0)])
        cell = B.simulate_breaker(entry, exit_, pnl, 0.05, 7, start_equity=1000.0)
        self.assertEqual(cell["halts"], 0)
        self.assertEqual(cell["trades_taken"], 2)

    def test_halt_time_clipped_at_window_end(self):
        entry, exit_, pnl = _stream([(0, 1, -100.0), (2, 1, 10.0)])
        cell = B.simulate_breaker(entry, exit_, pnl, 0.05, 14,
                                  start_equity=1000.0,
                                  window_end_ms=int(5 * DAY))
        self.assertAlmostEqual(cell["time_halted_days"], 3.0)  # day2 -> day5


class TestGate(unittest.TestCase):
    def test_gate_requires_both_conditions_in_one_cell(self):
        cells = [
            {"threshold": 0.02, "cooldown_days": 3,
             "max_dd_pct": -3.0, "net_pnl_usd": 900.0},   # DD cut 40%, net 90%
            {"threshold": 0.03, "cooldown_days": 7,
             "max_dd_pct": -4.9, "net_pnl_usd": 990.0},   # DD cut 2% only
        ]
        gate = B.evaluate_gate(cells, baseline_net=1000.0, baseline_max_dd_pct=-5.0)
        self.assertTrue(gate["passes"])
        self.assertEqual(len(gate["qualifying_cells"]), 1)

    def test_gate_fails_when_split_across_cells(self):
        cells = [
            {"threshold": 0.02, "cooldown_days": 3,
             "max_dd_pct": -3.0, "net_pnl_usd": 700.0},   # DD ok, net 70%
            {"threshold": 0.05, "cooldown_days": 14,
             "max_dd_pct": -4.9, "net_pnl_usd": 990.0},   # net ok, DD not cut
        ]
        gate = B.evaluate_gate(cells, baseline_net=1000.0, baseline_max_dd_pct=-5.0)
        self.assertFalse(gate["passes"])


if __name__ == "__main__":
    unittest.main()
