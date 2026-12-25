# winner_forward_power — backtest (batch 76)

Window t in [1773525600000, 1798207200000); bars BTC/ETH 6856,
HYPE 6854. Pooled haircut (maker 9bp RT): 364 trades, net
$9,377.23, gross $12,013.67, fees $2,636.44, PF 1.50,
expectancy $25.76, sd $176.40, median -$32.62, win 42.0%,
Sharpe 2.40, maxDD -3.4%. Taker (11bp RT): net $8,760.91,
gross $11,966.62, fees $3,205.72, PF 1.46. (Counted print is
the dow+hammer re-run extended 1 day from batch 75 — 1 new
close lost -$118.32; NOT new alpha. This diagnostic is on the
same trades and is not double-counted.)

Bootstrap (seed 20261225, 50,000 paths, iid from pooled
in-sample per-trade net PnL, starting cum -$1,077.55 at n=15),
haircut: P(cum > 0 by n=20) 0.022 (median cum -$1,007.65),
by n=30 0.150 (median -$749.99, q05 -$1,708.18, q95 +$512.01),
by n=50 0.413 (median -$223.81); P(ever > 0 by n=50) 0.524.
Required avg net/trade to break even: $215.51 by n=20,
$71.84 by n=30, $30.79 by n=50 — vs in-sample expectancy
$25.76 (dow $24.02 n=243; hammer $29.27 n=121). Power at
n=30 (fresh samples): P(mean > 0) 0.782, P(one-sided t-test
detects exp > 0 at 5%) 0.134 — an n=30 forward sample is
severely underpowered for formal detection even under the
in-sample distribution. Taker sensitivity: P(recover by
n=30) 0.142, same verdict.

Verdict: **FAIL** the pre-registered gate (0.150 < 0.20).
Honest read: under the in-sample hypothesis itself, the
forward hole (-$1,077.55, n=15) most likely persists past
n=30 and is a coin flip by n=50; the proposed n=20
falsification point would be crossed only 2.2% of the time
even if the book were exactly as good in-sample as it looks.
That cuts both ways: n=20 cannot falsify, and recovery
cannot vindicate on any near horizon. Selection caveat
stands (Bonferroni p~0.75, batch 62); forward paper (now
cum -$1,180.22, n=16, PF 0.20 after OOS day 18) remains the
arbiter, no sizing up.
