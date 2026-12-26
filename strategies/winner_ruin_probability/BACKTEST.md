# winner_ruin_probability — backtest (batch 77)

Window t in [1773525600000, 1798293600000); bars BTC/ETH 6880,
HYPE 6878. Pooled haircut (maker 9bp RT): 364 trades, net
$9,377.23, gross $12,013.67, fees $2,636.44, PF 1.50,
expectancy $25.76, sd $176.40, median -$32.62, win 42.0%,
Sharpe 2.40, maxDD -3.4%. Taker (11bp RT): net $8,760.91,
gross $11,966.62, fees $3,205.72, PF 1.46, expectancy $24.07.
(Counted print is the dow+hammer re-run extended 1 day from
batch 76 — no new closes, identical net; NOT new alpha. This
diagnostic is on the same trades and is not double-counted.)

Bootstrap ruin (seed 20261226, 20,000 paths, horizon 500
trades, iid from pooled per-trade net PnL, fixed trade size
~$10k notional, ruin = cum PnL <= -bankroll at any point),
haircut: P(ruin) = 0.0154 at $2,000 bankroll, 0.0000 at
$5,000 (0 of 20,000 paths), 0.0000 at $10,000. Median max
drawdown along paths $1,632.58 (q75 $2,007.06, q95
$2,789.20); P(cum > 0 at 500 trades) 0.9999, median final
cum +$12,898.23 (q05 +$6,593.33, q95 +$19,478.06). Taker
sensitivity: P(ruin at $5,000) still 0.0000; at $2,000 it
rises to 0.0200, median maxDD $1,697.67.

Verdict: **PASS** the pre-registered gate (0.0000 < 0.05 at
$5k). Honest read: this is the least surprising PASS in the
ledger — with in-sample expectancy $25.76/trade and sd
$176.40, 500 trades compound to ~+$12.9k median, so a $5k
bankroll is ~28 sd-of-one-trade deep and iid paths essentially
never touch it; even a $2k bankroll (5x leverage on the
backtested notional) ruins only 1.5% of paths. The number is
only as good as its two false assumptions: iid resampling
destroys the loss clustering/autocorrelation found in batches
71/74, so true ruin is higher than printed, and the in-sample
distribution of selected winners is exactly what forward paper
(cum -$1,180.22, n=16, PF 0.20) is contradicting. Ruin math
says sizing is not the binding constraint IF the edge were
real; it says nothing about whether it is. Selection caveat
stands (Bonferroni p~0.75, batch 62); no sizing up.
