"""Unit tests for selection_correction. Synthetic only: no network, no data/.

Run from repo root:
    python3 -m unittest discover -s strategies/selection_correction -t .
"""

import unittest

from strategies.selection_correction import correction as corr

# Batch-61 sign-flip p-values (winner_placebo/results.json), as literals
# so the tests never read the data cache or another unit's results.
P = {"day_of_week_effect": 0.004899510048995101,
     "hammer": 0.05399460053994601,
     "combined": 0.0010998900109989002}


class TestFalsePositives(unittest.TestCase):
    def test_expected_counts(self):
        self.assertAlmostEqual(corr.expected_false_positives(100), 5.0)
        self.assertAlmostEqual(corr.expected_false_positives(300), 15.0)
        self.assertAlmostEqual(corr.expected_false_positives(678), 33.9)

    def test_prob_at_least_one(self):
        self.assertAlmostEqual(
            corr.prob_at_least_one_false_positive(100), 1 - 0.95 ** 100)
        self.assertGreater(corr.prob_at_least_one_false_positive(678), 0.999999)

    def test_invalid_trials(self):
        with self.assertRaises(ValueError):
            corr.expected_false_positives(0)


class TestAdjustments(unittest.TestCase):
    def test_bonferroni_combined(self):
        self.assertAlmostEqual(corr.bonferroni_adjust(P["combined"], 100), 0.109989, places=6)
        self.assertAlmostEqual(corr.bonferroni_adjust(P["combined"], 678), 0.745725, places=6)

    def test_bonferroni_caps_at_one(self):
        self.assertEqual(corr.bonferroni_adjust(P["hammer"], 100), 1.0)
        self.assertEqual(corr.bonferroni_adjust(0.9, 678), 1.0)

    def test_familywise_sidak_below_bonferroni(self):
        for p in P.values():
            for m in (100, 300, 678):
                self.assertLessEqual(corr.familywise_p(p, m),
                                     corr.bonferroni_adjust(p, m) + 1e-12)

    def test_familywise_single_trial_is_p(self):
        self.assertAlmostEqual(corr.familywise_p(0.03, 1), 0.03)

    def test_bh_best_case_values(self):
        bh100 = corr.bh_adjust_best_case(P, 100)
        self.assertAlmostEqual(bh100["combined"], 0.109989, places=6)   # rank 1
        self.assertAlmostEqual(bh100["day_of_week_effect"], 0.244976, places=6)  # rank 2
        self.assertEqual(bh100["hammer"], 1.0)                            # rank 3, capped
        bh678 = corr.bh_adjust_best_case(P, 678)
        self.assertAlmostEqual(bh678["combined"], 0.745725, places=6)
        self.assertEqual(bh678["day_of_week_effect"], 1.0)
        self.assertEqual(bh678["hammer"], 1.0)

    def test_bh_never_exceeds_bonferroni(self):
        for m in (100, 300, 678):
            bh = corr.bh_adjust_best_case(P, m)
            for label, p in P.items():
                self.assertLessEqual(bh[label], corr.bonferroni_adjust(p, m) + 1e-12)

    def test_bh_monotone_in_p(self):
        bh = corr.bh_adjust_best_case(P, 300)
        self.assertLessEqual(bh["combined"], bh["day_of_week_effect"])
        self.assertLessEqual(bh["day_of_week_effect"], bh["hammer"])

    def test_invalid_p(self):
        with self.assertRaises(ValueError):
            corr.bonferroni_adjust(1.5, 100)
        with self.assertRaises(ValueError):
            corr.bh_adjust_best_case(P, 2)  # family smaller than #p-values


class TestSensitivityTable(unittest.TestCase):
    def test_shape(self):
        rows = corr.sensitivity_table(P, (100, 300, 678))
        self.assertEqual([r["trials"] for r in rows], [100, 300, 678])
        self.assertAlmostEqual(rows[2]["expected_false_positives"], 33.9)
        self.assertAlmostEqual(
            rows[2]["per_label"]["combined"]["bonferroni_p"], 0.745725, places=6)


class TestTStat(unittest.TestCase):
    def test_known_value(self):
        # mean 2, sd sqrt(2.5)... x=[1,2,3,4]: mean 2.5, sd 1.290994, t=3.87298
        self.assertAlmostEqual(corr.t_stat([1, 2, 3, 4]), 3.872983, places=5)

    def test_zero_mean_and_degenerate(self):
        self.assertAlmostEqual(corr.t_stat([10, -10] * 10), 0.0)
        self.assertEqual(corr.t_stat([5.0]), 0.0)
        self.assertEqual(corr.t_stat([]), 0.0)


class TestNullSimulation(unittest.TestCase):
    PNLS = [120.0, -80.0, 45.0, -30.0, 200.0, -150.0, 60.0, -55.0] * 25

    def test_seeded_reproducible(self):
        a = corr.simulate_best_of_n(self.PNLS, (10, 50), n_reps=50, seed=7,
                                    observed_t=2.0)
        b = corr.simulate_best_of_n(self.PNLS, (10, 50), n_reps=50, seed=7,
                                    observed_t=2.0)
        self.assertEqual(a, b)

    def test_max_grows_with_n(self):
        sim = corr.simulate_best_of_n(self.PNLS, (1, 100), n_reps=200, seed=3,
                                      observed_t=3.0)
        self.assertGreater(sim["by_trials"]["100"]["max_t"]["mean"],
                           sim["by_trials"]["1"]["max_t"]["mean"])
        self.assertGreaterEqual(sim["by_trials"]["100"]["max_abs_t"]["p95"],
                                sim["by_trials"]["100"]["max_t"]["p95"])

    def test_empirical_p_in_range(self):
        sim = corr.simulate_best_of_n(self.PNLS, (10,), n_reps=100, seed=1,
                                      observed_t=99.0)
        self.assertAlmostEqual(
            sim["by_trials"]["10"]["max_t"]["empirical_p_ge_observed"], 1 / 101)

    def test_sign_of_input_irrelevant(self):
        a = corr.simulate_best_of_n(self.PNLS, (10,), n_reps=50, seed=5)
        b = corr.simulate_best_of_n([-x for x in self.PNLS], (10,),
                                    n_reps=50, seed=5)
        self.assertEqual(a["by_trials"], b["by_trials"])


class TestGate(unittest.TestCase):
    def test_batch61_numbers_fail(self):
        gate = corr.evaluate_gate(corr.bonferroni_adjust(P["combined"], 678))
        self.assertFalse(gate["passes"])

    def test_small_p_passes(self):
        self.assertTrue(corr.evaluate_gate(0.049)["passes"])
        self.assertFalse(corr.evaluate_gate(0.05)["passes"])  # strict <


if __name__ == "__main__":
    unittest.main()
