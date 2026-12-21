# winner_block_bootstrap — Calibration (batch 72)

## Question
Batch 71 found pooled per-trade net PnL serially correlated
(lag1 rho +0.381 pooled, +0.438 dow), so an iid bootstrap CI
for expectancy is too narrow. Does a moving-block bootstrap,
which preserves local dependence, still put the whole 95% CI
for mean per-trade net PnL above zero?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff the pooled moving-block bootstrap 95% percentile CI
for mean per-trade net PnL at block length 10 has lower bound
> 0. PASS means expectancy is positive even after resampling
that respects the dependence batch 71 measured. FAIL means
the dependence-aware CI includes zero (or worse). Fails
closed if <30 pooled trades. Threshold and block length fixed
before any batch-72 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 71 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1797861600000). Sort by exit_t (ties: entry_t,
underlying, coin). Moving-block bootstrap (non-circular):
blocks of length L drawn uniformly from start positions
0..n-L with replacement, ceil(n/L) blocks concatenated and
truncated to n, mean recorded; 4000 resamples, fixed seed 72
(pooled; per-underlying seeds 73/74 in sorted slug order).
Block lengths 5/10/20 plus L=1 (= iid bootstrap) for width
comparison. Percentile 95% CI (2.5/97.5), bootstrap SE,
CI width and width ratio vs iid, fraction of resample means
<= 0. Pooled and per underlying. Diagnostic only, same trades.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands — a CI above zero does NOT undo
selection). Block bootstrap assumes stationarity; regime
shifts and equity-scaled PnL magnitudes violate it mildly.
Block length is a tuning choice (hence 5/10/20 sensitivity);
too short understates dependence, too long leaves few distinct
blocks. Percentile CI, no studentization/BCa. Exit-order
adjacency is not calendar adjacency.

Result: PASS — pooled haircut block-10 95% CI [$7.02, $50.92],
lower bound > 0; width x1.21 vs iid [$9.86, $46.06]. Dow
L=20 crosses zero; hammer block CIs narrower than iid. See
BACKTEST.md.
