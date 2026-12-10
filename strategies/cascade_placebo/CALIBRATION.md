# Calibration — cascade_placebo (batch 61)

## Question

Batch 60's `cascade_filter_v2` dir3 rule beat no-filter by only
~$108 combined and blanket6 by only ~$47 — margins small enough to
be pure noise from vetoing a handful of entries. This unit is
falsification: does vetoing the *specific* entries dir3 vetoes do
better than vetoing the *same number* of randomly chosen entries?

## Gate — pre-registered BEFORE any results were computed

PASS requires, under the primary cost model
(maker-with-adverse-selection-haircut, 9bp round trip):

- dir3's combined net improvement over no-filter exceeds the 95th
  percentile of the random-veto placebo distribution of combined
  net improvement over no-filter (200 seeded draws).

Anything else is FAIL. Per-underlying numbers are diagnostic only.
The blanket6 count-matched placebo is reported for context and is
not gated on.

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1796911200000), 2026-03-14 22:00 UTC → 2026-12-10 14:00 UTC excl. | Batch-61 fixed window. Note: one day longer than batch 60's window, so the real dir3/blanket6/none numbers here will differ slightly from batch 60's; the placebo comparison is internal to this window. |
| Cost model (primary) | maker-haircut 9bp RT, configs reused from `cascade_filter_v2/risk.py` | The ledger's graduation model. |
| Cost model (sensitivity) | taker 11bp RT, real variants only | Reported alongside, not gated on. |
| Veto count matching | Per underlying AND per coin AND per side: count raw entry signals the real rule vetoes (long entries blocked, short entries blocked separately); each placebo draw vetoes exactly that many randomly chosen raw entries of the same side in the same underlying/coin | Matches the dose exactly; only *which* entries are vetoed is randomised. Side-matching is stricter than the minimum (total-count) matching. |
| Draws | 200 per rule (dir3-count and blanket6-count), seeds 61011 / 61012 | Percentile resolution ~0.5pt. |
| Blanket6 placebo shape | Count-matched random entry veto (same method, blanket6's larger veto count), NOT random 6-bar windows | The question is whether the *count* of vetoed entries explains the improvement; window shape is a second-order feature. Stated plainly so nobody reads it as a window-shaped placebo. |
| Improvement | Combined net (both underlyings, all coins) minus combined net of no-filter on the same window | No-filter is a fixed constant across draws, so ranking improvements = ranking nets. |
| Percentile | numpy linear-interpolation percentile; percentile rank = fraction of placebos strictly below real (+0.5 per tie); empirical p = (1 + #{placebo ≥ real}) / 201 | Fixed before running. |

## Caveats stated up front

- Random vetoes change which trades the harness takes next (a
  vetoed entry frees the book for a later signal), so placebo nets
  are full backtest reruns, not trade-deletion arithmetic. That is
  the honest comparison: dir3 also gets that same knock-on effect.
- The vetoed-entry counts are small (dir3 vetoes few signals), so
  the placebo distribution will be wide and lumpy; that lumpiness
  is itself the finding if the gate fails.
- Selection: dir3 was designed after seeing blanket6's mixed
  batch-57 result, so even a PASS is in-sample evidence only.

## What was NOT tuned

No draw count, seed, matching granularity, or gate threshold was
chosen after seeing results. Cascade definition, dir3/blanket6
rules, underlyings, and risk configs are imported unchanged from
`cascade_filter_v2`; the only new manipulation is randomising
which entries get vetoed.
