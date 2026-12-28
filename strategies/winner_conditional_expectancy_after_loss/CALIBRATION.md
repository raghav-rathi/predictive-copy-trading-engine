# winner_conditional_expectancy_after_loss — Calibration (batch 79)

## Question
Does the pooled dow+hammer book do worse on the trade after a
loss — i.e. would standing aside after losses (a common risk
overlay) have helped, or does it just skip positive-expectancy
trades? Conditional expectancy / win rate / n for the next trade
after: prev win, prev loss, two consecutive losses, two
consecutive wins, prev trade in the worst decile.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff after-loss expectancy >= $0 (standing aside after
losses not warranted). Fails closed if <30 after-loss trades.
Threshold fixed before any batch-79 run; not tuned after.
Significance of the after-loss minus after-win difference
(Welch t-test + seeded permutation) is reported honestly
either way; it is not part of the gate.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_kelly_fraction_audit (cascade_filter_v2 configs,
use_funding=False; haircut 9bp RT primary, taker 11bp
sensitivity), window t in [1773525600000, 1798466400000).
Trades ordered chronologically by exit_t; ties break by
entry_t, then underlying, coin, side (all ascending) —
deterministic. Win = net PnL > 0, loss = net PnL < 0 (a zero
prev is neither and breaks streaks). Worst decile: prev net
PnL <= 10th percentile of all pooled net PnLs. Difference
after-loss minus after-win: Welch two-sample t-test
(unequal variances, two-sided) and a seeded two-sided
permutation test (20000 label shuffles, seed 20261228,
+1 smoothing). Diagnostic only, same trades; the counted
print is the dow+hammer re-run extended 1 day, not new alpha,
and this diagnostic is not double-counted.

## Limitations
The pooled sequence mixes six (strategy, coin) books whose
trades overlap in time: "previous trade" is the previous
close in pooled exit order, not a causal predecessor in the
same book, and a real stand-aside rule would act per book at
entry time, before the previous pooled trade has even closed.
So this tests serial dependence in the pooled close sequence,
not an implementable overlay. In-sample selected registry
winners (selection caveat, Bonferroni p~0.75 from batch 62
stands; forward OOS contradicts the in-sample book). Slices
overlap (two-losses and worst-decile are subsets of
after-loss); conditional trades are autocorrelated, so both
p-values are optimistic. Multiple slices, one gate — the
non-gate slices are descriptive.

Result: FAIL — after-loss expectancy -$24.29 (n=214) < $0;
after-win +$91.50 (n=153), diff -$115.80, Welch p=4.0e-9,
permutation p=5.0e-5. See BACKTEST.md.
