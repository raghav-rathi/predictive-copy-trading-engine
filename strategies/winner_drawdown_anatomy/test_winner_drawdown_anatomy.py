"""Unit tests for winner_drawdown_anatomy (synthetic, no network)."""
import unittest

import pandas as pd

from strategies.winner_drawdown_anatomy.drawdown import analyze, episodes


def _trades(pnls, step_days=1):
    out = []
    for i, net in enumerate(pnls):
        t = int((i + 1) * step_days * 86_400_000)
        out.append({"underlying": "hammer", "coin": "BTC", "side": "long",
                    "entry_t": t - 3_600_000, "exit_t": t,
                    "exit_reason": "signal", "net_pnl": float(net),
                    "gross_pnl": float(net) + 1.0, "fees_usd": 1.0})
    return pd.DataFrame(out)


class TestDrawdown(unittest.TestCase):
    def test_no_drawdown(self):
        a = analyze(_trades([10, 10, 10]))
        self.assertEqual(a["max_dd_usd"], 0.0)
        self.assertTrue(a["gate"]["passes"])

    def test_known_drawdown(self):
        a = analyze(_trades([100, -40, -30, 200]))
        self.assertAlmostEqual(a["max_dd_usd"], 70.0)
        self.assertAlmostEqual(a["recovery_factor"], 230.0 / 70.0)

    def test_deep_drawdown_fails(self):
        a = analyze(_trades([100, -9000, 100]))
        self.assertFalse(a["gate"]["passes"])

    def test_unrecovered_episode(self):
        import numpy as np
        eps = episodes(np.array([0, 86_400_000, 2 * 86_400_000]),
                       np.array([100.0, 120.0, 90.0]))
        self.assertEqual(len(eps), 1)
        self.assertIsNone(eps[0]["recovery_t"])

    def test_empty_fails_closed(self):
        self.assertFalse(analyze(_trades([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
