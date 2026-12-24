# winner_equity_curve_r2 — backtest (batch 75)

Window t in [1773525600000, 1798120800000); bars BTC/ETH 6832,
HYPE 6830. Pooled haircut (maker 9bp RT): 363 trades, net
$9,495.55, gross $12,128.16, fees $2,632.61, PF 1.51,
expectancy $26.16, win 42.1%, Sharpe 2.42, maxDD -3.4%.
Taker (11bp RT): net $8,879.22, PF 1.47. (Counted print is the
dow+hammer re-run extended 1 day from batch 74 — 2 new closes
lost -$259.61; NOT new alpha. This diagnostic is on the same
trades and is not double-counted.)

Haircut curve fit (cumulative PnL vs trade index): pooled
R^2 0.922, K 3.43, slope $22.58/trade, residual std $689.42.
Dow: R^2 0.720, K 1.60, slope $16.86/trade. Hammer: R^2 0.896,
K 2.92, slope $37.24/trade. Taker pooled R^2 0.909, K 3.16.

Verdict: **PASS** the pre-registered gate on the pooled book.
Honest read: pooling two underlyings straightens the line —
dow alone would fail the R^2 bar, consistent with its serial
correlation (batch 71) and halved expectancy (batch 67).
Cumulative-series R^2 is mechanically high for any trending
sample, so this PASS is weak evidence. Selection caveat stands: Bonferroni p~0.75
(batch 62), forward paper (cum -$1,077.55, n=15, PF 0.22 after
OOS day 17) remains the arbiter, no sizing up.
