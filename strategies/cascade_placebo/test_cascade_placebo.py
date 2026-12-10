"""Unit tests for cascade_placebo. Synthetic only: no network, no data/ cache.

Run from repo root:
    python3 -m unittest discover -s strategies/cascade_placebo -t .
"""

import unittest
from types import SimpleNamespace

import numpy as np
import pandas as pd

from strategies.cascade_placebo import placebo as pl


def _frame(n=60):
    """Entries everywhere; veto columns set on known bars."""
    df = pd.DataFrame({
        "long_entry": np.ones(n, dtype=bool),
        "short_entry": np.ones(n, dtype=bool),
        "long_exit": np.zeros(n, dtype=bool),
        "short_exit": np.zeros(n, dtype=bool),
        "stand_aside": np.zeros(n, dtype=bool),
        "stand_aside_dir_long": np.zeros(n, dtype=bool),
        "stand_aside_dir_short": np.zeros(n, dtype=bool),
    })
    df.loc[10:15, "stand_aside"] = True          # 6 bars
    df.loc[20:22, "stand_aside_dir_long"] = True  # 3 bars
    df.loc[30:31, "stand_aside_dir_short"] = True  # 2 bars
    df.loc[40, "long_exit"] = True
    df.loc[41, "short_exit"] = True
    return df


class TestVetoCounts(unittest.TestCase):
    def test_none_vetoes_nothing(self):
        self.assertEqual(pl.veto_counts(_frame(), "none"), {"long": 0, "short": 0})

    def test_blanket6_counts_both_sides(self):
        self.assertEqual(pl.veto_counts(_frame(), "blanket6"),
                         {"long": 6, "short": 6})

    def test_dir3_counts_per_side(self):
        self.assertEqual(pl.veto_counts(_frame(), "dir3"),
                         {"long": 3, "short": 2})

    def test_counts_only_where_entry_exists(self):
        df = _frame()
        df.loc[20:22, "long_entry"] = False
        self.assertEqual(pl.veto_counts(df, "dir3")["long"], 0)

    def test_unknown_variant_rejected(self):
        with self.assertRaises(ValueError):
            pl.veto_counts(_frame(), "nope")


class TestRandomVeto(unittest.TestCase):
    def test_removes_exactly_count_per_side(self):
        df = _frame()
        rng = np.random.default_rng(7)
        out = pl.apply_random_veto(df, {"long": 3, "short": 2}, rng)
        self.assertEqual(int(out["long_entry"].sum()), 60 - 3)
        self.assertEqual(int(out["short_entry"].sum()), 60 - 2)

    def test_only_removes_never_adds(self):
        df = _frame()
        df.loc[::2, "long_entry"] = False
        out = pl.apply_random_veto(df, {"long": 5, "short": 0},
                                   np.random.default_rng(7))
        self.assertFalse((out["long_entry"] & ~df["long_entry"]).any())

    def test_exits_unchanged(self):
        out = pl.apply_random_veto(_frame(), {"long": 10, "short": 10},
                                   np.random.default_rng(7))
        self.assertTrue(out.loc[40, "long_exit"])
        self.assertTrue(out.loc[41, "short_exit"])
        self.assertEqual(int(out["long_exit"].sum()), 1)

    def test_zero_veto_identity(self):
        df = _frame()
        out = pl.apply_random_veto(df, {"long": 0, "short": 0},
                                   np.random.default_rng(7))
        self.assertTrue((out["long_entry"] == df["long_entry"]).all())
        self.assertTrue((out["short_entry"] == df["short_entry"]).all())

    def test_seeded_reproducible(self):
        a = pl.apply_random_veto(_frame(), {"long": 4, "short": 4},
                                 np.random.default_rng(11))
        b = pl.apply_random_veto(_frame(), {"long": 4, "short": 4},
                                 np.random.default_rng(11))
        self.assertTrue((a["long_entry"] == b["long_entry"]).all())
        self.assertTrue((a["short_entry"] == b["short_entry"]).all())

    def test_overveto_rejected(self):
        with self.assertRaises(ValueError):
            pl.apply_random_veto(_frame(10), {"long": 11, "short": 0},
                                 np.random.default_rng(7))

    def test_output_bool_no_nan(self):
        out = pl.apply_random_veto(_frame(), {"long": 3, "short": 3},
                                   np.random.default_rng(7))
        for c in ("long_entry", "short_entry", "long_exit", "short_exit"):
            self.assertEqual(out[c].dtype, bool)
            self.assertFalse(out[c].isna().any())


class TestDistributionSummary(unittest.TestCase):
    def test_rank_and_p95(self):
        s = pl.distribution_summary(list(range(100)), observed=99.0)
        self.assertEqual(s["percentile_rank"], 99.5)
        self.assertAlmostEqual(s["p95"], 94.05)
        self.assertAlmostEqual(s["empirical_p_ge"], 2 / 101)

    def test_observed_below_all(self):
        s = pl.distribution_summary([1.0, 2.0, 3.0], observed=-5.0)
        self.assertEqual(s["percentile_rank"], 0.0)
        self.assertEqual(s["empirical_p_ge"], 1.0)


class TestCombineAndGate(unittest.TestCase):
    def test_combine_pools_trades(self):
        def fake(nets):
            trades = pd.DataFrame({
                "net_pnl": nets,
                "gross_pnl": [x + 1.0 for x in nets],
                "fees_usd": [1.0] * len(nets),
            })
            return SimpleNamespace(trades=trades,
                                   equity=pd.Series([10_000.0, 10_100.0, 10_050.0]))
        m = pl.combine_results([(np.array([0, 1, 2]), fake([100.0, -50.0])),
                                (np.array([0, 1, 2]), fake([25.0]))])
        self.assertEqual(m["trades"], 3)
        self.assertAlmostEqual(m["net_pnl_usd"], 75.0)
        self.assertAlmostEqual(m["profit_factor"], 2.5)

    def test_combine_zero_trades(self):
        empty = SimpleNamespace(
            trades=pd.DataFrame(columns=["net_pnl", "gross_pnl", "fees_usd"]),
            equity=pd.Series([10_000.0, 10_000.0]))
        m = pl.combine_results([(np.array([0, 1]), empty)])
        self.assertEqual(m["trades"], 0)
        self.assertEqual(m["net_pnl_usd"], 0.0)

    def test_gate(self):
        self.assertTrue(pl.evaluate_gate(108.0, 50.0)["passes"])
        self.assertFalse(pl.evaluate_gate(108.0, 200.0)["passes"])
        self.assertFalse(pl.evaluate_gate(50.0, 50.0)["passes"])


if __name__ == "__main__":
    unittest.main()
