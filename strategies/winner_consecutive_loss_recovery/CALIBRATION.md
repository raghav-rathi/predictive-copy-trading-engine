# winner_consecutive_loss_recovery — Calibration (batch 80)

## Question
How bad are the pooled dow+hammer book's losing streaks, and how
long does recovery take? For every maximal losing streak of
length >= 5 (pooled closed trades ordered by exit time, net
PnL < 0; a zero-PnL trade breaks a streak): depth ($ lost over
the streak and its length in trades), and recovery — trades and
calendar days after the streak ends until cumulative PnL first
regains its pre-streak level, or "unrecovered by window end".
Also the maximum drawdown episode of the pooled trade-close
cumulative PnL curve (starting at $0) and its recovery time
(peak -> trough -> regain of the peak level).

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (1) median recovery time across streaks >= 5 is
<= 30 trades (trades after the streak ends, recovery trade
inclusive; median over recovered streaks), AND (2) no streak
>= 5 is unrecovered at window end. Fails closed if <30 pooled
trades. If there are no streaks >= 5 at all, the gate passes
vacuously (median reported as null). Thresholds fixed before
any batch-80 run; not tuned after.

## Priors (why this may fail)
Batch 73: max consecutive losses 17. Batch 70: drawdown
duration 77.9% of days underwater. A book that spends most of
its life below a prior peak may well have slow streak recovery
and/or a late streak still unrecovered at window end. Expect
tension; report honestly either way.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_gain_to_pain_ratio (batch 79): cascade_filter_v2 configs
verbatim, use_funding=False; haircut 9bp RT primary, taker 11bp
sensitivity; window t in [1773525600000, 1798552800000).
Trades ordered by exit_t (entry_t tiebreak, stable). Recovery
measured on the pooled cumulative net PnL curve at trade
closes only — intra-trade marks and per-book equity curves are
not modelled, so depths are close-to-close, not worst-case.
Calendar days are exact exit-timestamp differences / 86400s,
reported both from streak end and from streak start. Diagnostic
only, same trades; the counted print is the dow+hammer re-run
extended 1 day, not new alpha, and this diagnostic is not
double-counted.

## Limitations
In-sample selected book (selection caveat, Bonferroni p~0.75
from batch 62 stands; forward OOS cum -$1,551.43, n=20 as of
batch 79 contradicts it) — diagnostic, not new alpha. Streaks
in pooled exit order interleave three coins and two strategies,
so a "streak" is a book-level experience, not a single
instrument's. Recovery to the pre-streak cumulative level is a
low bar late in a rising curve and a hard bar after a peak;
the max-DD episode is reported alongside for that reason.
Right-censoring: a streak near window end has little time to
recover, which the gate counts against the book by design.

Result: FAIL — median recovery 14 trades (<= 30) but the
terminal len-17 streak (Dec 14–28, depth $1,990.20) is
unrecovered at window end. See BACKTEST.md.
