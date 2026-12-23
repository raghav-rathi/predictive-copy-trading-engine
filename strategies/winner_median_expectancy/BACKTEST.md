# winner_median_expectancy — backtest (batch 74)

Window t in [1773525600000, 1798034400000); bars BTC/ETH 6808,
HYPE 6806. Pooled haircut (maker 9bp RT): 361 trades, net
$9,755.16, gross $12,375.81, fees $2,620.65, PF 1.53,
expectancy $27.02, win 42.4%, Sharpe 2.50, maxDD -3.4%.
Taker (11bp RT): net $9,138.02, PF 1.49. (Counted print is the
dow+hammer re-run extended 1 day from batch 73 — no new closes,
print identical; NOT new alpha. This diagnostic is on the same
trades and is not double-counted.)

Haircut per-trade net PnL centre: pooled mean $27.02, median
-$31.94, q25 -$109.56, q75 $112.71, interquartile mean -$22.02
(middle 181 trades), 10% trimmed mean -$2.64 (n=289), share
net > 0 42.4%, share above the mean 37.7%, mean-median gap
+$58.96. Per underlying: dow mean $25.89 / median -$27.82 /
IQM -$18.25 / trim10 $0.30; hammer mean $29.27 / median
-$43.48 / IQM -$28.81 / trim10 -$8.53. Taker pooled: median
-$33.01, IQM -$23.48, trim10 -$4.17 — same picture.

Verdict: **FAIL** the pre-registered gate on both legs
(interquartile mean -$22.02 vs gate > 0; median -$31.94 vs
gate >= -$25). Honest read: the typical trade and the middle
half of the book lose money; pooled expectancy is entirely a
right-tail phenomenon, consistent with batch 73's trim result
and batch 68's concentration. That does not make the mean
fake — tails are real fills — but it means the edge, if any,
is a lottery-ticket shape that needs many trades to realise
and will look like steady bleeding in any short window (as
forward paper, cum -$765.78 n=13 PF 0.28, currently does).
Selection caveat stands: Bonferroni p~0.75 (batch 62); no
sizing up.
