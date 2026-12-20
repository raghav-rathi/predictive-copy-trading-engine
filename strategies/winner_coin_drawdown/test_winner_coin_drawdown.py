"""Synthetic tests for winner_coin_drawdown. No cache/network."""

import unittest

import pandas as pd

from strategies.winner_coin_drawdown.coin_dd import analyze, drawdown_stats

H = 3_600_000
START = 1773525600000


def frame(rows):
    base = {"side": "long", "gross_pnl": 0.0, "fees_usd": 0.0,
            "underlying": "hammer", "coin": "BTC", "net_pnl": 0.0}
    out = []
    for i, r in enumerate(rows):
        d = {**base, **r}
        d.setdefault("exit_t", START + (i + 1) * 24 * H)
        d["entry_t"] = d["exit_t"] - H
        out.append(d)
    return pd.DataFrame(out)


def coin_rows(coin, pnls):
    return [{"coin": coin, "net_pnl": p} for p in pnls]


class TestCoinDrawdown(unittest.TestCase):
    def test_drawdown_math(self):
        # Equity 0,100,60,160: maxDD 40 from peak 100, net 160.
        s = drawdown_stats(frame(coin_rows("BTC", [100.0, -40.0, 100.0])),
                           20_000.0)
        self.assertAlmostEqual(s["max_dd_usd"], 40.0)
        self.assertAlmostEqual(s["max_dd_to_net"], 0.25)
        self.assertAlmostEqual(s["recovery_factor"], 4.0)
        self.assertAlmostEqual(s["underwater_share_of_exits"], 1 / 3)
        self.assertTrue(s["recovered"])

    def test_all_coins_healthy_passes(self):
        rows = (coin_rows("BTC", [100.0, -40.0, 100.0])
                + coin_rows("ETH", [50.0, -10.0, 50.0])
                + coin_rows("HYPE", [80.0, -20.0, 80.0]))
        a = analyze(frame(rows))
        self.assertTrue(a["gate"]["passes"])
        self.assertAlmostEqual(a["pooled"]["net_pnl_usd"], 390.0)

    def test_one_coin_deep_dd_fails(self):
        # HYPE: peak 100, trough -100 (DD 200), net 50 -> ratio 4.
        rows = (coin_rows("BTC", [100.0, -10.0, 100.0])
                + coin_rows("ETH", [100.0, -10.0, 100.0])
                + coin_rows("HYPE", [100.0, -200.0, 150.0]))
        a = analyze(frame(rows))
        self.assertEqual(a["gate"]["worst_coin"], "HYPE")
        self.assertFalse(a["gate"]["passes"])

    def test_negative_coin_fails(self):
        rows = (coin_rows("BTC", [100.0]) + coin_rows("ETH", [100.0])
                + coin_rows("HYPE", [-50.0]))
        self.assertFalse(analyze(frame(rows))["gate"]["passes"])

    def test_unrecovered_underwater(self):
        s = drawdown_stats(frame(coin_rows("BTC", [100.0, -30.0])), 20_000.0)
        self.assertFalse(s["recovered"])
        self.assertAlmostEqual(s["longest_underwater_days"], 1.0)

    def test_empty_fails_closed(self):
        a = analyze(frame([]))
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])


if __name__ == "__main__":
    unittest.main()
