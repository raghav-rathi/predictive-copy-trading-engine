# winner_calmar_ratio — backtest (batch 78)

Window t in [1773525600000, 1798380000000); bars BTC/ETH 6904,
HYPE 6902. Pooled haircut (maker 9bp RT): 365 trades, net
$9,241.23, gross $11,886.72, fees $2,645.49, PF 1.49,
expectancy $25.32, win 41.9%, Sharpe 2.36, maxDD -3.4%
(combine_results basis). Taker (11bp RT): net $8,623.90,
gross $11,840.60, fees $3,216.70, PF 1.45, expectancy $23.63.
(Counted print is the dow+hammer re-run extended 1 day from
batch 77 — 365 vs 364 trades, net $9,241.23 vs $9,377.23;
NOT new alpha. This diagnostic is on the same trades and is
not double-counted.)

Calmar (haircut, $30k capital = 3 books x $10k, 287.67 window
days, 289 daily buckets, 162 days with closes): total net
$9,241.23, final equity $39,241.23, annualized return 39.09%,
max drawdown $2,057.28 (5.84% of peak), Calmar 6.70,
Sterling-style 2.47. Underwater 227/289 days (78.5%) — the
curve spends most of its life below a prior peak despite the
small maxDD. Taker sensitivity: ann return 36.47%, maxDD
$2,108.20 (6.00%), Calmar 6.08, Sterling 2.28, underwater
227/289 (78.5%).

Verdict: **PASS** the pre-registered gate (Calmar 6.70 >= 1.0).
Honest read: this is the least informative pass of the three —
a 39% annualized return on a $30k base with only 5.84% daily
maxDD is what a selected in-sample winner book looks like by
construction, and 78.5% underwater time is the truer texture.
Forward paper (n=16, cum -$1,180.22) remains the arbiter;
no sizing up.
