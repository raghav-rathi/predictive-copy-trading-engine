# winner_median_expectancy — Calibration (batch 74)

## Question
Batch 73 found pooled dow+hammer expectancy survives 5%
winsorization ($18.14 vs raw $27.02) but trimming the tails cuts
it to $7.16. Where does the centre of the per-trade net PnL
distribution sit? If the median and the middle half of trades lose
heavily while the mean is positive, the book is a tail lottery,
not a repeatable per-trade edge.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH hold on the pooled haircut book:
1. interquartile mean (mean of trades with net PnL within
   [q25, q75]) > 0;
2. pooled median per-trade net PnL >= -$25.
FAIL means the typical / middle-half trade does not carry the
mean. Fails closed if <30 pooled trades. Thresholds fixed before
any batch-74 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 73 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798034400000). For pooled and per-underlying
per-trade net PnL: n, mean, median, q25/q75 (linear-interpolation
percentiles), interquartile mean (trades within [q25, q75]
inclusive), 10% trimmed mean (floor(10% of n) dropped per tail),
share of trades net > 0, share above the mean, mean-median gap.
Diagnostic only, same trades; counted print is the dow+hammer
re-run extended 1 day, not new alpha, and this diagnostic is not
double-counted as independent capital.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands — a healthy centre does NOT undo selection).
Per-trade PnL in dollars mixes equity-scale effects across the
window (position size scales with equity), so quartiles blend
early small trades with later larger ones. The interquartile mean
and trimmed mean are constructed statistics, not tradeable books:
real fills keep their tails. Quartile bounds estimated in-sample.

Result: FAIL — interquartile mean -$22.02 vs gate > 0, median
-$31.94 vs gate >= -$25 (mean +$27.02). See BACKTEST.md.
