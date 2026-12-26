# winner_ruin_probability — Calibration (batch 77)

## Question
At the fixed trade size as backtested (~$10k notional/trade), what
is the bootstrap probability that the pooled dow+hammer book's
cumulative net PnL ever falls to -$B (ruin of a $B bankroll) within
500 trades, for B = $2,000 / $5,000 / $10,000? Also: median maximum
drawdown along bootstrap paths, and P(cumulative PnL > 0 at the
500-trade horizon)?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff ruin probability at the $5,000 bankroll over 500 trades
< 0.05 under the iid bootstrap. FAIL means a $5k bankroll backing
~$10k-notional trades faces >=5% ruin risk even under the
in-sample distribution. Fails closed if <30 pooled trades.
Threshold fixed before any batch-77 run of this unit; not tuned
after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 76 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity for the $5k bankroll),
window t in [1773525600000, 1798293600000). Bootstrap: seeded RNG
(seed 20261226), 20,000 paths, horizon 500 trades, iid resampling
with replacement from pooled per-trade net PnL at fixed trade size
(no resizing as equity moves). Ruin = cumulative PnL <= -bankroll
at any point along the path. Max drawdown per path is peak-to-
trough of cumulative PnL including the 0 start. Diagnostic only,
same trades; the counted print is the dow+hammer re-run extended
1 day, not new alpha, and this diagnostic is not double-counted
as independent capital.

## Limitations
iid bootstrap ignores the autocorrelation and loss clustering
found in earlier batches (batch 71: lag-1 PnL autocorrelation
+0.381; batch 74: losses cluster, wins do not), so ruin
probabilities here are UNDERSTATED — real clustered drawdowns
hit a fixed bankroll harder than shuffled trades do. It also
assumes future trades match the in-sample distribution of
selected registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands), fixed ~$10k notional regardless of
bankroll (no Kelly/fractional resizing, no margin liquidation
mechanics, no funding), and per-trade PnL mixes equity-scale
effects across the window. The 0.05 bar is a judgement call
fixed a priori.

Result: PASS — ruin probability at $5,000 bankroll 0.0000 (0/20,000 paths) vs gate < 0.05; at $2,000 it is 0.0154. See BACKTEST.md.
