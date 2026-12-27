# winner_effective_bets — backtest (batch 78)

Window t in [1773525600000, 1798380000000); bars BTC/ETH 6904,
HYPE 6902. Pooled haircut (maker 9bp RT): 365 trades, net
$9,241.23, gross $11,886.72, fees $2,645.49, PF 1.49,
expectancy $25.32, win 41.9%, Sharpe 2.36, maxDD -3.4%.
Taker (11bp RT): net $8,623.90, gross $11,840.60, fees
$3,216.70, PF 1.45, expectancy $23.63. (Counted print is the
dow+hammer re-run extended 1 day from batch 77 — 1 new close,
net -$136.00 vs batch 77; NOT new alpha. This diagnostic is on
the same trades and is not double-counted.)

6h single-linkage clustering: 169 clusters (46.3% of 365
trades), trades/cluster mean 2.16, median 2, max 5,
singletons 73 (43.2% of clusters); histogram size->clusters
{1:73, 2:13, 3:68, 4:13, 5:2} — the size-3 mode is the
BTC/ETH/HYPE same-signal triplet. Largest cluster by |net|:
$1,573.28 over 3 trades, 17.0% of pooled net. Effective bets
1/sum(abs-net-share^2) = 80.08. Cluster win rate 42.0%,
cluster expectancy $54.68. Sensitivities: 1h linkage 183
clusters (50.1%), EB 84.69, cluster win 41.5%, exp $50.50;
24h linkage 114 clusters (31.2%), EB 55.12, largest cluster
$2,126.39 (23.0% of net), cluster win 43.9%, exp $81.06.
Taker 6h: same 169 clusters, EB 80.80, largest $1,567.21
(18.2% of taker net), cluster exp $51.03.

Verdict: **FAIL** the pre-registered gate (46.3% < 50%).
Honest read: entry clustering is structural — dow/hammer fire
across 3 coins at once, so per-trade statistics (n=365)
overstate independent evidence by ~2-4.5x; effective sample
is ~80 bets by net-share weighting. Any significance claim
must use cluster-level n. Selection caveat stands; forward
paper remains arbiter, no sizing up.
