# winner_intramonth_profile — Calibration (batch 76)

## Question
Is the pooled dow+hammer book's net spread across the calendar
month, or concentrated in one week-of-month (a turn-of-month /
monthly-expiry artifact that would make the pooled print more
fragile than it looks)? Calendar concentration is already known
on other axes: weekend expectancy near zero (batch 71), 00Z
entries = 79% of net (batch 65). Intramonth position is the
remaining calendar axis.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH hold on the pooled haircut book:
1. no week-of-month (days 1-7, 8-14, 15-21, 22-28, 29-31 by
   UTC entry date) contributes > 50% of pooled net;
2. at least 3 of the 5 weeks are net-positive.
FAIL means intramonth concentration is a first-order fragility.
Fails closed if <30 pooled trades or pooled net <= 0 (share
undefined). Thresholds fixed before any batch-76 run; not tuned
after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 75 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798207200000). Net / expectancy / trade count
by week-of-month and by day-of-month tercile (1-10, 11-20,
21-31), pooled and per underlying; max week share of net.
Diagnostic only, same trades; counted print is the dow+hammer
re-run extended 1 day, not new alpha, and this diagnostic is
not double-counted as independent capital.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands). Week 5 (29-31) has fewer calendar days
and no February representation, so its trade count is
structurally smaller; shares are not day-count-normalised.
Entry-date attribution ignores hold spillover across bucket
boundaries. ~9.5 months of data = ~9-10 observations per bucket
per underlying-coin cell; bucket nets are noisy. The 50% / 3-of-5
bars are judgement calls fixed a priori.

Result: PASS — max week share 39.4% (days 1-7) vs gate <= 50%, 4/5 weeks net-positive vs gate >= 3. See BACKTEST.md.
