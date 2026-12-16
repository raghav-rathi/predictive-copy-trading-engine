"""Unit tests for dow_hammer_signal_overlap (synthetic, no network)."""
import unittest

import pandas as pd

from strategies.dow_hammer_signal_overlap.overlap import analyze

H = 3_600_000


def _frame(signals):
    """signals: list of (t, side) on a 10-bar hourly frame."""
    rows = [{"t": i * H, "long_entry": False, "short_entry": False}
            for i in range(10)]
    for t, side in signals:
        rows[t // H][f"{side}_entry"] = True
    return pd.DataFrame(rows)


def _frames(dow, hammer, coin="BTC"):
    return {("day_of_week_effect", coin): _frame(dow),
            ("hammer", coin): _frame(hammer)}


def _trades(rows):
    return pd.DataFrame([{
        "underlying": u, "coin": "BTC", "side": side,
        "entry_t": t, "exit_t": t + H, "exit_reason": "signal",
        "net_pnl": float(p)} for u, side, t, p in rows])


class TestOverlap(unittest.TestCase):
    def test_no_overlap_vacuous_expectancy_pass(self):
        a = analyze(_frames([(0, "long")], [(2 * H, "long")]),
                    _trades([("hammer", "long", 3 * H, 50.0)]))
        self.assertEqual(a["signals"]["overlap_bars"], 0)
        self.assertEqual(a["signals"]["jaccard"], 0.0)
        self.assertTrue(a["gate"]["expectancy_vacuous_pass"])
        self.assertTrue(a["gate"]["passes"])

    def test_overlap_pct_jaccard_same_and_opposite(self):
        # dow: long@0, short@H ; hammer: long@0, long@H, long@2H
        a = analyze(_frames([(0, "long"), (H, "short")],
                            [(0, "long"), (H, "long"), (2 * H, "long")]),
                    _trades([]))
        s = a["signals"]
        self.assertEqual(s["total_entry_signal_bars"], 5)
        self.assertEqual(s["overlap_bars"], 2)
        self.assertAlmostEqual(
            s["overlap_pct_of_all_entry_signals"], 40.0)
        self.assertEqual(s["same_side_overlap"], 1)       # long@0
        self.assertEqual(s["opposite_side_overlap"], 1)   # short vs long@H
        self.assertAlmostEqual(s["jaccard"], 2 / 3)
        self.assertFalse(a["gate"]["overlap_passes"])     # 40% >= 10%
        self.assertFalse(a["gate"]["passes"])

    def test_overlapped_trade_expectancy_gate(self):
        frames = _frames([(0, "long")], [(5 * H, "long")])
        # hammer trade entry_t=0 coincides with dow signal@0
        bad = analyze(frames, _trades([("hammer", "long", 0, -30.0),
                                       ("hammer", "long", 6 * H, 90.0)]))
        self.assertEqual(bad["literal_entry_t"]["overlapped"]["trades"], 1)
        self.assertEqual(
            bad["literal_entry_t"]["same_side_overlapped_trades"], 1)
        self.assertFalse(bad["gate"]["expectancy_passes"])
        self.assertFalse(bad["gate"]["passes"])
        good = analyze(frames, _trades([("hammer", "long", 0, 30.0)]))
        self.assertTrue(good["gate"]["passes"])  # 0% overlap, exp +30

    def test_aligned_variant_uses_entry_t_minus_1h(self):
        frames = _frames([(0, "long")], [(5 * H, "long")])
        # hammer executes at H off its signal; dow signalled at 0,
        # so aligned (entry_t-1h=0) overlaps, literal (H) does not.
        a = analyze(frames, _trades([("hammer", "long", H, 10.0)]))
        self.assertEqual(a["literal_entry_t"]["overlapped"]["trades"], 0)
        ali = a["signal_bar_aligned_entry_t_minus_1h"]
        self.assertEqual(ali["overlapped"]["trades"], 1)
        self.assertEqual(ali["same_side_overlapped_trades"], 1)

    def test_both_sides_same_bar_counted_once(self):
        frames = _frames([(0, "long"), (0, "short")], [(2 * H, "long")])
        a = analyze(frames, _trades([]))
        self.assertEqual(a["signals"]["dow_entry_signal_bars"], 1)

    def test_per_coin_split(self):
        frames = _frames([(0, "long")], [(0, "long")], coin="BTC")
        frames.update(_frames([(0, "long")], [(H, "long")], coin="ETH"))
        a = analyze(frames, _trades([]))
        self.assertEqual(a["signals_by_coin"]["BTC"]["overlap_bars"], 1)
        self.assertEqual(a["signals_by_coin"]["ETH"]["overlap_bars"], 0)

    def test_missing_signals_fails_closed(self):
        self.assertFalse(analyze({}, _trades([]))["gate"]["passes"])


if __name__ == "__main__":
    unittest.main()
