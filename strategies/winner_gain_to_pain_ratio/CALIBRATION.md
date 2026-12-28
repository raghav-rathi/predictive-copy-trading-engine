# winner_gain_to_pain_ratio — Calibration (batch 79)

## Question
Schwager's gain-to-pain ratio for the pooled dow+hammer book:
sum(all period net PnL) / |sum(losing period net PnL)|, periods
by trade exit time (UTC). Monthly primary (Schwager's original
granularity), daily secondary.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff monthly gain-to-pain (haircut) >= 1.0. Fails closed if
<30 pooled trades. Threshold fixed before any batch-79 run; not
tuned after. No losing month with positive net = unbounded
ratio, counts as >= gate.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_kelly_fraction_audit (cascade_filter_v2 configs,
use_funding=False; haircut 9bp RT primary, taker 11bp
sensitivity), window t in [1773525600000, 1798466400000).
Periods are calendar months/days containing at least one close;
zero-PnL periods add 0 to both sums, so excluding them is exact
(span counts reported alongside). Diagnostic only, same trades;
the counted print is the dow+hammer re-run extended 1 day, not
new alpha, and this diagnostic is not double-counted.

## Limitations
In-sample selected book (selection caveat, Bonferroni p~0.75
from batch 62 stands; forward OOS cum -$1,273.43, n=17 as of
batch 78 contradicts it) — diagnostic, not new alpha. Monthly
netting flatters: losing days inside winning months vanish from
the denominator, so the daily ratio is the honest granularity
check. Only 10 months (Mar/Dec partial) and few losing months
make the denominator small and the ratio fragile. Gain-to-pain
ignores ordering, drawdown depth, and capital base entirely.

Result: PASS — monthly 12.17 >= 1.0 (daily only 0.55). See
BACKTEST.md.
