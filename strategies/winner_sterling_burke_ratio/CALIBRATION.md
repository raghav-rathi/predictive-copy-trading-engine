# winner_sterling_burke_ratio — Calibration (batch 79)

## Question
Drawdown-adjusted return of the pooled dow+hammer book under
the Sterling and Burke ratios, which penalize the whole
drawdown-episode distribution instead of only the single worst
drawdown (Calmar, reported for reference).

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff Sterling >= 1.0 AND Burke >= 1.0 (haircut). Fails
closed if <30 pooled trades. Thresholds fixed before any
batch-79 run; not tuned after. No drawdown episodes with
positive net = unbounded ratios, counts as >= gate.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_kelly_fraction_audit (cascade_filter_v2 configs,
use_funding=False; haircut 9bp RT primary, taker 11bp
sensitivity), window t in [1773525600000, 1798466400000).
Daily equity = $10,000 + cumulative net PnL by exit day (UTC);
no-close days carried flat; span first-to-last exit day; the
$10k base is prepended as the day before the first exit
(batch-65 precedent) so an opening loss registers. Annualized
return is simple: (total net / 10,000) / years, years =
span_days / 365.25. Episodes are non-overlapping peak-to-trough
excursions of daily equity (final unrecovered episode kept);
episode DD fraction = (peak - trough) / peak. Sterling =
ann. return / mean(largest 3 episode DD fractions) (all if
fewer than 3); Burke = ann. return / sqrt(sum of squared
episode DD fractions); Calmar = ann. return / max DD fraction.
Diagnostic only, same trades; the counted print is the
dow+hammer re-run extended 1 day, not new alpha, and this
diagnostic is not double-counted.

## Limitations
In-sample selected book (selection caveat, Bonferroni p~0.75
from batch 62 stands; forward OOS cum -$1,273.43, n=17 as of
batch 78 contradicts it) — diagnostic, not new alpha. The $10k
base is a convention: the pooled book is six $10k sleeves, so
the annualized return and DD fractions are each ~6x their
$60k-base values; the ratios are only approximately
scale-invariant (peak equity in the DD denominator breaks exact
invariance). Daily realized equity understates intra-trade MTM
drawdown. Simple (non-compounded) annualization over a 0.78y
span flatters. A currently-unrecovered episode's depth is a
lower bound.

Result: PASS — Sterling 11.25, Burke 4.92, both >= 1.0. See
BACKTEST.md.
