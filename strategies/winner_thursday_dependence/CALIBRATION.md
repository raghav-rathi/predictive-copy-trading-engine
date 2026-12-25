# winner_thursday_dependence — Calibration (batch 76)

## Question
Batch 49 found ~75% of day_of_week_effect profit came from the
Thursday-short leg. Batch 71 showed weekend expectancy ($3.65)
far below weekday ($30.26), and batch 64 showed Thursday =
84.7% of dow net. Is the pooled dow+hammer book a diversified
weekday effect, or one weekday carrying the whole print? If
Thursday entries are removed entirely, does the pooled book
still make money?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH hold on the pooled haircut book:
1. Leave-Thursday-out pooled net (all pooled trades whose entry
   UTC weekday is not Thursday) > $0;
2. Thursday share of dow net (dow trades entered on Thursday,
   net / total dow net) <= 60%.
FAIL means the book is Thursday-dependent. Fails closed if <30
pooled trades or dow net <= $0 (share undefined). Thresholds
fixed before any batch-76 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 75 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798207200000). Entry weekday from entry_t in
UTC (Mon=0 .. Sun=6). Per-weekday trade count / net / expectancy
for dow alone and pooled; Thursday share of dow net;
leave-Thursday-out pooled net / PF / expectancy. Diagnostic
only, same trades; counted print is the dow+hammer re-run
extended 1 day, not new alpha, and this diagnostic is not
double-counted as independent capital.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands). Weekday is entry weekday; multi-day holds
attribute all PnL to the entry day. Thursday share is a ratio of
two noisy sums and can exceed 100% or go negative when other
weekdays lose. Removing Thursday is a counterfactual slice, not
a tradeable variant (capital/sizing would change). The 60% bar
is a judgement call fixed a priori.

Result: FAIL — leave-Thursday-out pooled net +$3,734.86 > $0, but Thursday share of dow net 92.3% > 60% cap. See BACKTEST.md.
