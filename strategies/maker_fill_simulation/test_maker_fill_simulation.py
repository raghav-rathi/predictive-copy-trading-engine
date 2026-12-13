"""Unit tests for maker_fill_simulation. Synthetic only: no network,
no data/ cache.

Run from repo root:
    HOME=/tmp/empty python3 -m unittest discover \
        -s strategies/maker_fill_simulation -t .
"""

import unittest

import pandas as pd

from strategies.maker_fill_simulation import maker_fill as mf
from strategies.maker_fill_simulation import risk as cfg

HOUR = 3_600_000


def candles(rows):
    """rows: (h, l, c) per bar -> candle frame starting at t=0."""
    return pd.DataFrame({
        "t": [i * HOUR for i in range(len(rows))],
        "h": [r[0] for r in rows], "l": [r[1] for r in rows],
        "c": [r[2] for r in rows],
    })


def trade(side="long", entry_bar=1, exit_bar=6, entry_px=101.0,
          qty=2.0, gross=20.0, fees=1.0, coin="BTC"):
    return {
        "coin": coin, "side": side, "underlying": "hammer",
        "entry_t": entry_bar * HOUR, "exit_t": exit_bar * HOUR,
        "entry_px": entry_px, "exit_px": entry_px + gross / qty,
        "qty": qty, "gross_pnl": gross, "fees_usd": fees,
        "net_pnl": gross - fees,
    }


# Signal bar (idx0) closes 100 -> limit 100 for entry at bar1.
# Long fills only when a later bar's low < 100 (strict).
DIP = candles([(101, 99, 100),      # signal bar, close 100
               (102, 100.5, 101),   # entry bar: low above limit
               (101, 99.5, 100),    # bar2: low 99.5 < 100 -> fill, delay 1
               (103, 100, 102), (104, 101, 103), (105, 102, 104),
               (106, 103, 105)])
TOUCH_ONLY = candles([(101, 99, 100), (102, 100.0, 101), (103, 100.0, 102),
                      (104, 101, 103), (105, 102, 104), (106, 103, 105),
                      (107, 104, 106)])
RUNAWAY = candles([(101, 99, 100), (105, 101, 104), (108, 104, 107),
                   (110, 107, 109), (112, 109, 111), (99, 95, 96),
                   (98, 94, 95)])  # dip only at bar5, outside K=4 window
SHORT_SPIKE = candles([(101, 99, 100), (99.5, 98, 99), (100.0, 97, 98),
                       (101.0, 98, 100), (102, 99, 101), (103, 100, 102),
                       (104, 101, 103)])  # high >100 first at bar3


class TestSimulateFills(unittest.TestCase):
    def test_long_fill_strict_through_and_adjustment(self):
        out = mf.simulate_fills(pd.DataFrame([trade()]), {"BTC": DIP})
        row = out.iloc[0]
        self.assertTrue(row["filled"])
        self.assertEqual(row["limit_px"], 100.0)
        self.assertEqual(row["fill_delay_bars"], 1)
        # improvement (101-100)*2 = +2 on gross 20 -> adj net 22-1.
        self.assertAlmostEqual(row["adj_gross_pnl"], 22.0)
        self.assertAlmostEqual(row["adj_net_pnl"], 21.0)
        self.assertFalse(row["fill_after_exit"])

    def test_touch_does_not_fill(self):
        out = mf.simulate_fills(pd.DataFrame([trade()]),
                                {"BTC": TOUCH_ONLY})
        self.assertFalse(out.iloc[0]["filled"])
        self.assertEqual(out.iloc[0]["fill_delay_bars"], -1)

    def test_dip_after_k_window_is_missed(self):
        out = mf.simulate_fills(pd.DataFrame([trade()]), {"BTC": RUNAWAY})
        self.assertFalse(out.iloc[0]["filled"])
        # ...but a wider K would catch it (window logic, not tuning).
        out6 = mf.simulate_fills(pd.DataFrame([trade()]),
                                 {"BTC": RUNAWAY}, k_bars=6)
        self.assertTrue(out6.iloc[0]["filled"])
        self.assertEqual(out6.iloc[0]["fill_delay_bars"], 4)

    def test_short_fill_and_adjustment(self):
        # Short entry 99, limit 100: improvement (100-99)*2 = +2.
        t = trade(side="short", entry_px=99.0, gross=20.0)
        out = mf.simulate_fills(pd.DataFrame([t]), {"BTC": SHORT_SPIKE})
        row = out.iloc[0]
        self.assertTrue(row["filled"])
        self.assertEqual(row["fill_delay_bars"], 2)  # bar3 high 101 > 100
        self.assertAlmostEqual(row["adj_net_pnl"], 21.0)

    def test_short_touch_does_not_fill(self):
        frame = candles([(101, 99, 100), (100.0, 98, 99), (100.0, 97, 98),
                         (99, 96, 97), (98, 95, 96), (97, 94, 95),
                         (96, 93, 94)])
        t = trade(side="short", entry_px=99.0)
        out = mf.simulate_fills(pd.DataFrame([t]), {"BTC": frame})
        self.assertFalse(out.iloc[0]["filled"])

    def test_fill_after_exit_flagged(self):
        # Exit at bar1, fill dip at bar2 -> flagged, still filled.
        t = trade(exit_bar=1)
        out = mf.simulate_fills(pd.DataFrame([t]), {"BTC": DIP})
        self.assertTrue(out.iloc[0]["filled"])
        self.assertTrue(out.iloc[0]["fill_after_exit"])

    def test_worse_limit_entry_reduces_pnl(self):
        # Long baseline entry 99 < limit 100 (gap down at open):
        # filling at the limit is worse: adj gross 20 - 1*2 = 18.
        t = trade(entry_px=99.0)
        out = mf.simulate_fills(pd.DataFrame([t]), {"BTC": DIP})
        self.assertAlmostEqual(out.iloc[0]["adj_net_pnl"], 17.0)

    def test_missing_columns_and_unknown_coin_raise(self):
        with self.assertRaises(ValueError):
            mf.simulate_fills(pd.DataFrame([{"coin": "BTC"}]),
                              {"BTC": DIP})
        with self.assertRaises(ValueError):
            mf.simulate_fills(pd.DataFrame([trade(coin="SOL")]),
                              {"BTC": DIP})


class TestSummarizeAndGate(unittest.TestCase):
    def _book(self, n_filled, n_missed, filled_gross=20.0,
              missed_gross=20.0):
        rows = [trade(gross=filled_gross) for _ in range(n_filled)]
        rows += [trade(gross=missed_gross, entry_px=104.0)
                 for _ in range(n_missed)]
        # Filled rows see DIP; missed rows need runaway candles, so
        # simulate the two groups against their own frames and join.
        parts = []
        if n_filled:
            parts.append(mf.simulate_fills(
                pd.DataFrame(rows[:n_filled]), {"BTC": DIP}))
        if n_missed:
            parts.append(mf.simulate_fills(
                pd.DataFrame(rows[n_filled:]), {"BTC": RUNAWAY}))
        return pd.concat(parts, ignore_index=True)

    def test_summarize_partition_and_selection_gap(self):
        # 3 filled (adj net 21 each), 1 missed (baseline net 19).
        s = mf.summarize(self._book(3, 1))
        self.assertAlmostEqual(s["fill_rate"], 0.75)
        self.assertTrue(s["partition_check"]["partitions_exactly"])
        self.assertAlmostEqual(s["filled_book"]["net_pnl_usd"], 63.0)
        self.assertAlmostEqual(
            s["missed_at_baseline_prices"]["net_pnl_usd"], 19.0)
        self.assertAlmostEqual(s["entry_price_improvement_usd"], 6.0)
        self.assertAlmostEqual(s["selection_gap_expectancy_usd"], 0.0)

    def test_gate_passes_when_fills_keep_expectancy(self):
        gate = mf.evaluate_gate(mf.summarize(self._book(3, 1)))
        self.assertTrue(gate["fill_rate_ok"])
        self.assertTrue(gate["expectancy_ok"])
        self.assertTrue(gate["passes"])

    def test_gate_fails_on_low_fill_rate(self):
        gate = mf.evaluate_gate(mf.summarize(self._book(1, 3)))
        self.assertFalse(gate["fill_rate_ok"])
        self.assertFalse(gate["passes"])

    def test_gate_fails_on_adverse_selection(self):
        # Fills are the losers, misses the winners: ratio << 0.70.
        book = self._book(3, 1, filled_gross=-30.0, missed_gross=200.0)
        gate = mf.evaluate_gate(mf.summarize(book))
        self.assertTrue(gate["fill_rate_ok"])
        self.assertFalse(gate["expectancy_ok"])
        self.assertFalse(gate["passes"])

    def test_empty_fails_closed(self):
        empty = pd.DataFrame(columns=["filled", "fill_delay_bars",
                                      "fill_after_exit", "net_pnl",
                                      "gross_pnl", "adj_net_pnl",
                                      "adj_gross_pnl", "fees_usd"])
        s = mf.summarize(empty)
        self.assertEqual(s["fill_rate"], 0.0)
        self.assertFalse(mf.evaluate_gate(s)["passes"])


class TestRiskConstants(unittest.TestCase):
    def test_window_k_and_costs(self):
        self.assertEqual(cfg.START_MS, 1773525600000)
        self.assertEqual(cfg.END_MS, 1797170400000)
        self.assertEqual(cfg.K_BARS, 4)
        for haircut, taker in ((cfg.RISK_DOWE_HAIRCUT, cfg.RISK_DOWE_TAKER),
                               (cfg.RISK_HAMMER_HAIRCUT, cfg.RISK_HAMMER_TAKER)):
            self.assertAlmostEqual(
                2 * (haircut.fee_rate + haircut.slippage_rate), 0.0009)
            self.assertAlmostEqual(
                2 * (taker.fee_rate + taker.slippage_rate), 0.0011)


if __name__ == "__main__":
    unittest.main()
