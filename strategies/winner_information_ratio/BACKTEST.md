# winner_information_ratio — backtest (batch 78)

Window t in [1773525600000, 1798380000000); bars BTC/ETH 6904,
HYPE 6902. Pooled haircut (maker 9bp RT): 365 trades, net
$9,241.23, gross $11,886.72, fees $2,645.49, PF 1.49,
expectancy $25.32, win 41.9%, Sharpe 2.36, maxDD -3.4%.
Taker (11bp RT): net $8,623.90, gross $11,840.60, fees
$3,216.70, PF 1.45, expectancy $23.63. (Counted print is the
dow+hammer re-run extended 1 day from batch 77 — 1 new close,
net -$136.00 vs batch 77; NOT new alpha. This diagnostic is on
the same trades and is not double-counted.)

Daily (289 UTC days, zero-filled; 162 nonzero pooled days):
pooled mean $31.98/day, sd $283.87; benchmark ($10k BTC B&H)
mean -$9.37/day, sd $241.59, total -$2,707.19. Excess mean
$41.34/day, tracking error $387.66/day ($7,406.26 annualized),
IR = 41.34/387.66*sqrt(365) = 2.0375. Correlation pooled vs
benchmark -0.0826, beta -0.0971. Taker sensitivity: excess
$11,331.08, mean $39.21/day, TE $386.18/day, IR 1.9397,
corr -0.0819, beta -0.0956.

Verdict: **PASS** the pre-registered gate (IR 2.0375 >= 0.5).
Honest read: much of the excess is benchmark drag — BTC B&H
lost $2,707 on $10k over the window, so a flat book would
already post positive excess; and the $10k notional choice
scales IR (a larger benchmark notional raises TE and lowers
IR). The durable facts are near-zero correlation/beta: daily
book PnL is not a disguised BTC long. Selection caveat stands
(Bonferroni p~0.75, batch 62); forward paper remains arbiter,
no sizing up.
