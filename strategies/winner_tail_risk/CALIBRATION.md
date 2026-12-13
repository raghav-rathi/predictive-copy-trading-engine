# Calibration — winner_tail_risk (batch 64)

## Gate (pre-registered, before running)
Question: are the pooled dow+hammer winners' tails bounded
relative to their edge, or does a handful of trades / days carry
the loss side?

**PASS only if BOTH hold** under the primary maker-haircut 9bp RT
cost model, on the pooled closed trades:

1. **CVaR95 per trade > -3 x expectancy** (mean net PnL/trade), AND
2. **worst-10 trades' share of gross losses < 40%**
   (sum |worst 10 net PnL| / sum |all losing net PnL|).

Anything else is FAIL, reported as-is. Taker 11bp is a sensitivity
read only and cannot flip the verdict. No threshold tuned after
seeing numbers; this gate was written before the runner ran.

## Method / definitions (fixed a priori)
- Same pooled book as winner_coin_split: dow+hammer x BTC/ETH/HYPE,
  window t in [1773525600000, 1797170400000) (2026-03-14 22:00 ->
  2026-12-13 14:00 UTC excl.), cascade_filter_v2 risk configs,
  $10k per (slug, coin) sub-book, combine_results for pooled
  Sharpe/maxDD. Diagnostic on one trade set; never double-count.
- CVaR_alpha per trade = mean of the worst k trades,
  k = max(1, ceil((1-alpha) * n)); reported for 95% and 99%.
- Skew / excess kurtosis: population moments of trade net PnL.
- Daily equity: pooled mark-to-market equity (6 sub-books summed
  on union timestamps, as combine_results) sampled at last bar of
  each UTC day; daily returns are close-to-close, first day has no
  return. Max single-day loss = min daily equity PnL ($ and %);
  worst exit-day realised PnL reported alongside.
- Downside deviation = sqrt(mean(min(0, r)^2)) over all daily
  returns (MAR 0); Sortino = mean(r)/downside_dev * sqrt(365).
- Gain-to-pain = sum(daily returns) / |sum(negative daily returns)|.
- In-sample diagnostic on selection-biased winners (batch 62
  selection correction failed): tails describe this window, they
  do not bound forward tails. Forward paper remains the arbiter.

## Outcome (recorded after the run; gate above unchanged)
**FAIL.** CVaR95 -$131.82/trade (k=18) vs floor -3x expectancy
-$92.77 (expectancy $30.92): tail depth 4.3x edge. Worst-10
share 7.8% of gross losses passes <40% easily. Taker agrees
(CVaR95 -$133.20, share 7.8%). Left tail is stop-truncated
(CVaR99 -$135.38, worst -$137.07); skew +1.95. See BACKTEST.md.
