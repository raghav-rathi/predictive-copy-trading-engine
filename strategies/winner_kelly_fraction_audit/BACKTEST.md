# winner_kelly_fraction_audit — backtest (batch 78)

Window t in [1773525600000, 1798380000000); bars BTC/ETH 6904,
HYPE 6902. Pooled haircut (maker 9bp RT): 365 trades, net
$9,241.23, gross $11,886.72, fees $2,645.49, PF 1.49,
expectancy $25.32, win 41.9%, Sharpe 2.36, maxDD -3.4%.
Taker (11bp RT): net $8,623.90, gross $11,840.60, fees
$3,216.70, PF 1.45, expectancy $23.63. (Counted print is the
dow+hammer re-run extended 1 day from batch 77 — 365 vs 364
trades, net $9,241.23 vs $9,377.23; NOT new alpha. This
diagnostic is on the same trades and is not double-counted.)

Haircut Kelly: p = 41.9%, avg win $183.55, avg loss -$88.88,
b = 2.065, binary f* = 0.1379. Empirical growth (multiplier
1 + f*net_pnl/100, $100 = 1% risk unit): growth-optimal
f = 0.11, g = 0.012394/trade; half-optimal f = 0.055,
g = 0.009700 (78% of max growth at half the stake);
g(f*) = 0.011494, g(f*/2) = 0.010984. Worst trade -$141.86
puts the ruin threshold at f = 0.705. Taker sensitivity:
b = 2.012, f* = 0.1305, growth-optimal f = 0.10,
g = 0.010786, g(half-optimal) = 0.008325.

Verdict: **PASS** the pre-registered gate (f* 0.1379 in
(0, 0.25] and g(half-optimal) 0.009700 > 0). Honest read:
binary and empirical Kelly roughly agree (0.14 vs 0.11) and
half-stake keeps most of the growth — but both are computed
on the selected in-sample distribution that forward paper
(n=16, cum -$1,180.22) is contradicting. This bounds sizing
IF the in-sample edge were real; it is not evidence that it
is, and no sizing up follows.
