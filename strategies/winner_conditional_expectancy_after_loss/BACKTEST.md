# winner_conditional_expectancy_after_loss — backtest (batch 79)

Window t in [1773525600000, 1798466400000); bars BTC/ETH 6928,
HYPE 6926. Pooled haircut (maker 9bp RT): 368 trades, net
$8,863.40, gross $11,528.36, fees $2,664.95, PF 1.46,
expectancy $24.09, win 41.6%, Sharpe 2.26, maxDD -3.4%.
Taker (11bp RT): net $8,246.11, gross $11,486.32, fees
$3,240.21, PF 1.42, expectancy $22.41. (Counted print is the
dow+hammer re-run extended 1 day from batch 78 — 368 vs 365
trades, net $8,863.40 vs $9,241.23; 3 new dow closes lost
-$377.83. NOT new alpha. This diagnostic is on the same
trades and is not double-counted.)

Conditional slices (haircut, exit-time order, ties entry_t /
underlying / coin / side; worst-decile threshold -$120.76):

| slice | n | expectancy | win% | net |
|---|---|---|---|---|
| after win | 153 | +$91.50 | 58.8 | +$14,000.19 |
| after loss | 214 | -$24.29 | 29.0 | -$5,199.12 |
| after two wins | 90 | +$90.22 | 56.7 | +$8,119.92 |
| after two losses | 151 | -$29.28 | 27.2 | -$4,420.88 |
| after worst-decile prev | 37 | -$37.67 | 18.9 | -$1,393.75 |

After-loss minus after-win diff -$115.80: Welch t=-6.11,
df=240.8, p=4.0e-9; seeded permutation (20000 draws, seed
20261228) p=5.0e-5 (floor at this draw count). Taker
sensitivity nearly identical: after-loss -$25.78 (n=214),
after-win +$89.55 (n=153), diff -$115.32, Welch p=3.9e-9,
permutation p=5.0e-5.

Verdict: **FAIL** the pre-registered gate (after-loss
expectancy -$24.29 < $0). Honest read: in pooled exit order,
wins and losses cluster extremely strongly — the next close
after a loss loses money on average in-sample, and the
difference is not sampling noise under either test. But the
pooled sequence interleaves six overlapping books: dow
trades on BTC/ETH/HYPE enter and exit together, so a losing
close is mechanically followed by its correlated siblings
closing at the same bar. That inflates the clustering and
means this does NOT establish that a per-book stand-aside
after a loss (decided at entry, in one book) would help;
batch 64 already found loss streaks cluster (z=-5.28). The
implementable version — skip a book's next entry after its
own loss — is a different, untested overlay. No sizing or
overlay change follows from this alone.
