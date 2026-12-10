# Calibration — winner_placebo (batch 61)

## Question

The copy thesis closed in batch 60. The only survivors are the two
registry winners, `day_of_week_effect` and `hammer`, now in forward
paper. This unit is falsification, not new alpha: is their in-sample
edge distinguishable from luck at all?

## Gate — pre-registered BEFORE any results were computed

PASS requires BOTH, under the primary cost model
(maker-with-adverse-selection-haircut, 9bp round trip):

1. Sign-flip permutation p < 0.05 for the COMBINED
   (day_of_week_effect + hammer, pooled closed trades) mean net PnL.
2. Real combined net PnL > 95th percentile of the entry-time-shift
   placebo distribution of combined net PnL.

Anything else is FAIL. No partial credit, no re-cutting the gate
after seeing the numbers. Per-underlying numbers are reported for
diagnosis only; the gate is on the combined book, because the
combined book is what forward paper is actually running.

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1796911200000), 2026-03-14 22:00 UTC → 2026-12-10 14:00 UTC excl. | Batch-61 fixed window; same start as batches 57–60, extended to today. |
| Cost model (primary) | maker-haircut 9bp RT (0.015% fee + 0.03% haircut per side), configs reused from `cascade_filter_v2/risk.py` | The ledger's graduation model. |
| Cost model (sensitivity) | taker 11bp RT, real (unshifted) run only | Reported alongside, not gated on. |
| Sign flips | 10,000, seed 61001, per underlying and pooled combined | p resolution ~1e-4. Flipping net PnL also flips the fee drag into a gain under the null, which makes the test conservative for a positive edge; stated, not hidden. p uses the +1 correction: (1 + #{flip ≥ obs}) / (10001). PF p-value reported the same way. |
| Fixed shifts | +24, +48, +72, +168 bars, reported individually | +168 preserves weekday+hour alignment, so for day_of_week_effect it is a weekday-preserving control, NOT a placebo; it is excluded from the placebo distribution and from the gate. |
| Random shifts | 200 draws without replacement, seed 61002, k uniform in 1..336 excluding multiples of 168 | Excluding multiples of 168 keeps every placebo weekday-misaligned for the day-of-week leg. Same k applied to both underlyings and all coins in a draw, preserving cross-asset timing correlation. |
| Shift mechanics | All four signal columns (long/short entry AND exit) shifted by k bars, False-filled at the head, signals shifted past the end dropped, no wraparound | Preserves signal count (up to edge drops), direction mix, and entry→exit spacing; only the timing alignment with prices is destroyed. Risk exits (stop/trail/max-hold) operate as usual. |
| Percentile | numpy linear-interpolation percentile; percentile rank = fraction of placebos strictly below real (+0.5 per tie) | Fixed before running. |

## Mandatory caveat: selection bias / multiple testing

These two strategies were selected as the best of ~670 strategies
tried across batches 22–60 on overlapping data. Even a clean PASS
here does NOT establish a real edge: the sign-flip and shift tests
condition on the already-selected winners, so their p-values are
not corrected for the search that found them. A Bonferroni-style
correction over ~670 trials would demand p ≲ 7.5e-5. The honest
reading: FAIL means the winners are indistinguishable from luck
even before multiple-testing correction (damning); PASS means only
"not obviously luck within-sample", and the forward-paper OOS
record remains the real test.

## What was NOT tuned

No shift set, seed, flip count, cost model, or gate threshold was
chosen after seeing results. The underlyings' entries, exits, risk
configs, and sizing are untouched; the only manipulations are sign
flips of closed-trade PnLs and rigid time shifts of signal columns.
