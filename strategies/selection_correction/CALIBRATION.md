# Calibration — selection_correction (batch 62)

## Question

Batch 61's `winner_placebo` PASSED its gate: combined sign-flip
p = 0.001100 for the registry winners (`day_of_week_effect` p =
0.004900, `hammer` p = 0.053995). But that test conditions on the
already-selected winners. The winners were picked from ~678 strategy
dirs built across batches on overlapping data. What is p = 0.0011
worth after correcting for that search?

## Gate — pre-registered BEFORE any results were computed

PASS only if the **combined Bonferroni-adjusted p < 0.05 at 678
trials** (678 = strategy dirs on main). Anything else is FAIL. No
partial credit, no re-cutting after seeing the numbers: the trial
count, the correction, and the threshold are fixed here, before the
runner was executed. (Arithmetic note, also fixed a priori: this gate
demands a raw p < 0.05/678 ≈ 7.4e-5; batch 61's 0.0011 is ~15x too
large, so the expected outcome is FAIL — the unit exists to put the
exact numbers on record, including how far short it falls and what
trial count the evidence could survive.)

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| p-values corrected | Batch-61 sign-flip `p_mean`, read verbatim from `strategies/winner_placebo/results.json`: combined 0.00109989, day_of_week_effect 0.00489951, hammer 0.05399460 | The audit target is batch 61's claim, not a re-run. |
| Trial counts | 100 / 300 / 678 sensitivity; gate at 678 | 678 dirs is an upper bound on independent trials (many are near-duplicates / meta-units), 100 is a charitable lower bound; the truth is in between and the table shows all three. |
| Corrections | Bonferroni min(1, m·p); BH q under best-case ranks 1–3; Sidak familywise 1−(1−p)^m | Bonferroni is rank-free and gates. BH best-case is the most charitable FDR reading — true ranks are unknown and any lower rank inflates q. Sidak is exact under independence. |
| Expected false positives | m·α and 1−(1−α)^m at α=0.05 | The base-rate context: at 678 trials, ~34 "significant" strategies are expected from pure noise. |
| Null simulation | 2,000 reps, seed 62001; each null strategy = random signs on the pooled winners' \|trade PnLs\| (current window, haircut, n=351); max t and max \|t\| over nested N=100/300/678; empirical p with +1 correction vs observed combined t | Preserves trade count and magnitude distribution; mean zero by construction. Nested N (first-N of 678) makes rows positively correlated across N — stated, not hidden. |
| Current-window trade set | t in [1773525600000, 1796997600000), BTC/ETH/HYPE 1h, cascade_filter_v2 configs (haircut 9bp RT primary, taker 11bp sensitivity), funding off | Same extraction as winner_placebo; supplies headline metrics, observed t, and sim magnitudes. Diagnostic only — NOT double-counted. |

## Caveats (mandatory reading)

- **Trial count is not exact.** 678 dirs overstates independent
  trials (correlated variants, meta-units, carry books); the
  effective count is unknowable. That is why the sensitivity table
  spans 100–678 — and why it matters that the combined p fails
  Bonferroni even at 100 trials (adjusted 0.110).
- **The combined p is itself post-selection.** Pooling the two
  winners into one book was a choice made after seeing both win;
  correcting it as one of m trials is already charitable.
- **Simulation null is stylised.** Sign-flipped magnitudes assume
  symmetric, independent trade PnLs and identical trade counts across
  null strategies. It calibrates the selection effect's size, not an
  exact p-value.
- A FAIL here does not prove the winners are noise; it proves the
  in-sample evidence cannot distinguish them from the best of a large
  noise search. Forward paper remains the only clean test.

## What was NOT tuned

No trial count, seed, rep count, correction flavour, or gate
threshold was chosen after seeing results. Underlyings, entries,
exits, risk configs, and sizing are untouched.
