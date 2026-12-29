"""Synthetic tests for winner_funding_at_entry_split.
No cache/network."""

import unittest

import numpy as np
import pandas as pd

from strategies.winner_funding_at_entry_split.funding_split import (
    analyze, funding_accrual_usd, funding_at_entry,
    receive_pay_label)

H = 3_600_000
T0 = 1773525600000


def funding(n=300, rate=0.0001):
    return pd.DataFrame({"t": T0 + H * np.arange(n),
                         "funding_rate": [rate] * n})


def trades(rows):
    """rows: (entry_offset_h, side, net_pnl, hold_h)."""
    return pd.DataFrame({
        "coin": ["BTC"] * len(rows),
        "underlying": ["hammer"] * len(rows),
        "side": [r[1] for r in rows],
        "entry_t": [T0 + r[0] * H for r in rows],
        "exit_t": [T0 + (r[0] + r[3]) * H for r in rows],
        "net_pnl": [r[2] for r in rows],
        "gross_pnl": [r[2] for r in rows],
        "fees_usd": [0.0] * len(rows),
        "qty": [1.0] * len(rows),
        "entry_px": [100.0] * len(rows),  # notional $100
        "exit_px": [100.0] * len(rows),
    })


class TestFundingAtEntry(unittest.TestCase):
    def test_exact_and_fallback_and_missing(self):
        df = funding()
        t, r = df["t"].to_numpy(), df["funding_rate"].to_numpy()
        self.assertAlmostEqual(funding_at_entry(t, r, T0 + 5 * H),
                               0.0001)
        # 30 min after an hour mark: last rate within 1h tolerance.
        self.assertAlmostEqual(
            funding_at_entry(t, r, T0 + 5 * H + H // 2), 0.0001)
        self.assertIsNone(funding_at_entry(t, r, T0 - H))


class TestAccrual(unittest.TestCase):
    def test_long_pays_positive_short_receives(self):
        df = funding()
        t, r = df["t"].to_numpy(), df["funding_rate"].to_numpy()
        # Hold (entry, entry+10h]: 10 hourly rates of 1bp on $100
        # notional = $0.10; long pays, short receives.
        usd, hours = funding_accrual_usd(t, r, T0, T0 + 10 * H,
                                         "long", 100.0)
        self.assertEqual(hours, 10)
        self.assertAlmostEqual(usd, -0.10)
        usd_s, _ = funding_accrual_usd(t, r, T0, T0 + 10 * H,
                                       "short", 100.0)
        self.assertAlmostEqual(usd_s, 0.10)

    def test_receive_pay_labels(self):
        self.assertEqual(receive_pay_label("long", 0.001),
                         "pays_funding")
        self.assertEqual(receive_pay_label("short", 0.001),
                         "receives_funding")
        self.assertEqual(receive_pay_label("long", -0.001),
                         "receives_funding")
        self.assertEqual(receive_pay_label("short", -0.001),
                         "pays_funding")
        self.assertEqual(receive_pay_label("long", 0.0),
                         "neutral_zero_funding")


class TestAnalyze(unittest.TestCase):
    def _funding_two_regimes(self):
        # First 150h positive funding, then negative.
        rates = [0.0001] * 150 + [-0.0002] * 150
        return {"BTC": pd.DataFrame(
            {"t": T0 + H * np.arange(300), "funding_rate": rates})}

    def test_pass_both_signs_positive(self):
        rows = ([(10 + j, "long", 10.0, 5) for j in range(40)]
                + [(160 + j, "short", 5.0, 5) for j in range(40)])
        a = analyze(trades(rows), self._funding_two_regimes())
        self.assertEqual(a["known_entry_funding_trades"], 80)
        self.assertTrue(a["gate"]["passes"])
        by = {b["bucket"]: b for b in a["by_sign"]}
        self.assertAlmostEqual(
            by["positive_funding"]["expectancy_usd"], 10.0)
        self.assertAlmostEqual(
            by["negative_funding"]["expectancy_usd"], 5.0)
        # Longs in +funding pay; shorts in -funding pay.
        rp = {b["bucket"]: b for b in a["by_receive_pay"]}
        self.assertEqual(rp["pays_funding"]["trades"], 80)
        self.assertEqual(len(a["by_tercile"]), 3)
        self.assertEqual(sum(b["trades"] for b in a["by_tercile"]), 80)

    def test_negative_expectancy_bucket_fails(self):
        rows = ([(10 + j, "long", 10.0, 5) for j in range(40)]
                + [(160 + j, "short", -5.0, 5) for j in range(40)])
        a = analyze(trades(rows), self._funding_two_regimes())
        self.assertFalse(a["gate"]["passes"])

    def test_small_bucket_fails_closed(self):
        rows = ([(10 + j, "long", 10.0, 5) for j in range(40)]
                + [(160 + j, "short", 5.0, 5) for j in range(10)])
        a = analyze(trades(rows), self._funding_two_regimes())
        self.assertFalse(a["gate"]["passes"])
        self.assertIn("reason", a["gate"])

    def test_accrual_total_sign(self):
        # 40 longs, 5h hold, +1bp/h on $100 -> -$0.05 each.
        rows = [(10 + j, "long", 10.0, 5) for j in range(40)]
        a = analyze(trades(rows), self._funding_two_regimes())
        ac = a["funding_accrual"]
        self.assertAlmostEqual(
            ac["hypothetical_funding_pnl_usd"], -2.0)
        self.assertAlmostEqual(ac["per_trade_usd"], -0.05)
        self.assertAlmostEqual(
            ac["net_if_funding_charged_usd"], 398.0)


if __name__ == "__main__":
    unittest.main()
