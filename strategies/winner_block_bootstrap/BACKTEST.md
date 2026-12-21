# winner_block_bootstrap — backtest (batch 72)

Window t in [1773525600000, 1797861600000); bars BTC/ETH 6760,
HYPE 6758. Pooled haircut (maker 9bp RT): 361 trades, net
$9,755.16, gross $12,375.81, fees $2,620.65, PF 1.53,
expectancy $27.02, win 42.4%, Sharpe 2.51, maxDD -3.4%.
Taker (11bp RT): net $9,138.02, PF 1.49. (Same pooled
dow+hammer book re-run extended 1 day from batch 71 — 3 new
closes, net -$358.32 vs batch 71's print; NOT new alpha.)

Haircut moving-block bootstrap (4000 resamples, seed 72),
95% percentile CI for mean per-trade net PnL: pooled iid
(L=1) [$9.86, $46.06], width $36.20; L=5 [$4.65, $51.85]
(width x1.30 vs iid); L=10 [$7.02, $50.92] (x1.21); L=20
[$7.59, $47.90] (x1.11). Split: dow L=10 [$0.74, $53.58]
(x1.27) but L=20 crosses zero [-$0.36, $49.79]; hammer block
CIs are NARROWER than iid (L=10 x0.85, [$5.40, $65.68] vs iid
[-$3.18, $68.07]) — its negative autocorrelation again.
Taker pooled L=10 [$5.28, $49.11]; taker dow L=5/L=10 both
cross zero.

Verdict: **PASS** the pre-registered gate (pooled haircut
block-10 CI lower bound $7.02 > 0). Honest read: respecting
the dependence batch 71 measured widens the pooled CI by
~20-30% and pulls the lower bound from $9.86 to ~$5-7, but
it stays above zero at every block length and under taker
costs. Dow alone is marginal (crosses zero at L=20 haircut,
L=5 taker). Selection caveat stands (Bonferroni p~0.75,
batch 62); forward paper remains the arbiter.
