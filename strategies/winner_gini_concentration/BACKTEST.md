# winner_gini_concentration — backtest (batch 74)

Window t in [1773525600000, 1798034400000); bars BTC/ETH 6808,
HYPE 6806. Pooled haircut (maker 9bp RT): 361 trades, net
$9,755.16, gross $12,375.81, fees $2,620.65, PF 1.53,
expectancy $27.02, win 42.4%, Sharpe 2.50, maxDD -3.4%.
Taker (11bp RT): net $9,138.02, PF 1.49. (Counted print is the
dow+hammer re-run extended 1 day from batch 73 — no new closes,
print identical; NOT new alpha. This diagnostic is on the same
trades and is not double-counted.)

Haircut concentration: pooled 153 wins / 208 losses, gross wins
$28,082.73, gross losses $18,327.58, win-Gini 0.458, loss-Gini
0.237, effective wins 82.4, effective losses 175.3, top decile
of wins (16 trades) = 32.3% of gross wins. Per underlying:
dow 103 wins, win-Gini 0.438, effective wins 61.3, top-decile
share 30.6% (11 trades); hammer 50 wins, win-Gini 0.491,
effective wins 23.6, top-decile share 34.7% (5 trades). Taker
pooled: win-Gini 0.462, effective wins 81.7, top-decile 32.4%.

Verdict: **PASS** the pre-registered gate (win-Gini 0.458 <=
0.65, effective wins 82.4 >= 40). Honest read: within the
winning trades, profit is not held by a tiny minority — ~82
equal-sized wins' worth of spread, top decile under a third of
gross wins. But this coexists with batch 68's top-10 = 63% of
*net* (net is a small difference of two large gross numbers)
and with winner_median_expectancy's FAIL this batch: wins are
broadly spread among themselves, yet the typical trade still
loses. Concentration of wins is not the book's problem; the
negative centre is. Selection caveat stands: Bonferroni p~0.75
(batch 62), forward paper (cum -$765.78, n=13) remains the
arbiter, no sizing up.
