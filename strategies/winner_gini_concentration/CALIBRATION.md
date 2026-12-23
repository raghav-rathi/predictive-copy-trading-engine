# winner_gini_concentration — Calibration (batch 74)

## Question
Batch 68 found winner PnL concentrated (top-10 trades = 63% of
net) and batch 73 found trimming tails removes most of
expectancy. How unequal is the distribution of the money itself:
is gross profit spread across many comparable wins, or held by a
small minority of trades (high Gini, few effective wins)?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH hold on the pooled haircut book:
1. Gini coefficient of gross wins (positive per-trade net PnLs)
   <= 0.65;
2. effective number of wins, (sum w)^2 / sum(w^2) over winning
   trades, >= 40.
FAIL means wins are too concentrated to read as a broad edge.
Fails closed if <30 pooled trades. Thresholds fixed before any
batch-74 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 73 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798034400000). For pooled and per-underlying
per-trade net PnL: Gini of gross wins, Gini of loss magnitudes,
effective number of wins (and losses, for context), and the
share of gross wins held by the top decile of winning trades
(largest ceil(10%) wins). Gini by the sorted formula, 0 = equal,
->1 = one trade takes all. Diagnostic only, same trades;
counted print is the dow+hammer re-run extended 1 day, not new
alpha, and this diagnostic is not double-counted as independent
capital.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands — low concentration does NOT undo
selection). Gini/effective-count on dollar PnL mixes equity-scale
effects across the window. Concentration statistics describe the
realised sample, not a tradeable book, and say nothing about
whether future wins will be similarly spread. The 0.65 / 40
thresholds are judgement calls fixed a priori, not derived from
a null distribution.

Result: PASS — win-Gini 0.458 vs gate <= 0.65, effective wins
82.4 vs gate >= 40. See BACKTEST.md.
