# Calibration — winner_bootstrap (batch 63)

## Question

Prior audits report the registry winners' (`day_of_week_effect`
+ `hammer`) pooled expectancy as a point estimate (~$31/trade
haircut in batch 62). A point estimate on ~350 trades with fat
tails says little: what is the sampling uncertainty on
expectancy and total net, and how often would a resampled book
of the same size lose money? This unit bootstraps the pooled
closed trades (maker-haircut costs) — iid resampling as the
primary inference, calendar-week block resampling as the
dependence-robust check.

## Gate — pre-registered BEFORE any results were computed

PASS requires, on the pooled combined book under the primary
cost model (maker-with-adverse-selection-haircut, 9bp round
trip):

- The lower bound of the 95% percentile-bootstrap confidence
  interval for per-trade expectancy (iid resampling, 20,000
  draws, seeded) is > $0.

Anything else is FAIL. The block-bootstrap interval, per-
underlying intervals, net-PnL interval, and P(expectancy ≤ 0)
are reported alongside but do NOT substitute for the gated
quantity; if the block interval disagrees with the iid interval,
that disagreement is reported as a finding (dependence matters),
not used to flip the verdict either way.

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1797084000000), 2026-03-14 22:00 UTC → 2026-12-12 14:00 UTC excl. | Batch-63 fixed window; same start as batches 57–62, extended to today. |
| Cost model | maker-haircut 9bp RT (0.015% fee + 0.03% haircut per side), configs reused from `cascade_filter_v2/risk.py` | The ledger's graduation model. Taker sensitivity is covered by sibling units; bootstrap inference is on the primary book only, fixed in advance. |
| Sample | All closed trades, both underlyings × BTC/ETH/HYPE, pooled | The combined book is the unit every prior gate used. Per-underlying bootstraps reported for attribution. |
| iid bootstrap | Resample n trades with replacement, 20,000 draws, seed 63001; percentile 95% CI (2.5/97.5) for expectancy and net (= mean × n); P(expectancy ≤ 0) = fraction of draws ≤ 0 | Percentile interval makes no normality assumption on a skewed PnL distribution. 20k draws keep Monte-Carlo error on the 2.5th percentile small vs the effect size. |
| Block bootstrap | Group trades by UTC calendar week of entry (Monday floor); resample whole weeks with replacement (as many weeks as observed), 10,000 draws, seed 63002; expectancy = mean of resampled trades (n varies), net = sum | Trades cluster in market-wide weeks (correlated coins/underlyings); iid resampling understates uncertainty if weekly dependence is real. Whole-week blocks preserve within-week dependence. |
| Also reported | Observed n, mean, sd, median, win%, PF; bootstrap SE; 90% CI | Context for judging whether the 95% bound is marginal or comfortable. |

## Mandatory caveats

- **Bootstrap does not fix selection.** The winners were picked
  from ~670 strategies on overlapping data; batch 62's
  Bonferroni correction (p = 0.7457 at 678 trials) already
  killed the significance claim. A bootstrap CI conditions on
  this sample being the population — it measures sampling
  noise around a selected winner, so even a PASS here is
  "the in-sample edge is not obviously a few lucky trades",
  NOT evidence the edge is real OOS. Forward paper remains
  the decision path.
- Trades are not independent: same-coin overlap across
  underlyings, shared market weeks, and equity-compounded
  sizing all induce dependence. The iid interval is therefore
  optimistic; the week-block interval is the honest width, and
  both are printed side by side.
- PnL is in dollars at compounded sizing, not per-unit-risk
  returns; late-sample trades are larger. The bootstrap treats
  dollars as exchangeable, which slightly overweights the
  recent regime. Stated, not corrected post hoc.
- Percentile intervals are first-order accurate and can
  undercover for skewed distributions at this n; no BCa/
  studentized variant was pre-registered, so none is gated on.

## What was NOT tuned

No draw count, seed, block length, interval type, or gate
threshold was chosen after seeing results. The underlyings'
entries, exits, risk configs, and sizing are untouched; this
unit only resamples the closed trades the baseline book
produces.

## Outcome (recorded after the run; gate above unchanged)

**PASS.** Pooled n = 351, expectancy $30.92 (SD $177.49, median
−$27.05). iid 95% CI [$12.76, $49.85] — lower bound > $0, gate
met; P(expectancy ≤ 0) = 0.0004; CI95 net [$4,478.25,
$17,496.70]. Week-block (39 weeks) CI [$6.73, $54.93],
P = 0.0051 — wider, same sign, no disagreement to report.
Hammer alone does not clear zero at 95% under either scheme
(iid lower −$4.64); pooling carries the gate. Selection caveat
above is binding: batch 62 Bonferroni p = 0.7457 stands,
bootstrap does not fix it.
